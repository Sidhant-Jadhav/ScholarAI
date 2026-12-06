"""ScholarAI: academic RAG assistant with a local-first Streamlit workspace."""
from __future__ import annotations

from pathlib import Path
import time

import pandas as pd
import streamlit as st

from config import settings
from rag.llm import GroqProvider
from rag.models import RetrievedChunk
from rag.pdf_processor import PDFProcessingError, inspect_pdf
from rag.pipeline import Pipeline
from rag.question_bank import extract_questions, select_module
from rag.resources import MIB, available_memory_bytes, estimate_required_memory, is_large_document
from rag.session_limits import reserve_timestamps as reserve_session_timestamps
from rag.summarizer import summarize_pages, summarize_topic
from ui.components import brand, citations, page_heading, source_from_payload, source_payload
from ui.theme import apply_theme
from utils.export import answers_to_markdown

ROOT = Path(__file__).resolve().parent
PRIMARY_NAV = ["Overview", "My Library", "Ask ScholarAI", "Question Bank", "Smart Summarizer"]
SECONDARY_NAV = ["Developer Lab", "Settings", "About"]
ROLES = ["Reference Textbook", "Question Bank", "Lecture Notes", "Syllabus",
         "Previous Year Question Paper", "Other Reference Material"]
ANSWER_STYLES = ["Detailed explanation", "Short answer", "Beginner-friendly explanation",
                 "Exam-oriented answer", "2-mark answer", "5-mark answer", "8-mark answer", "10-mark answer"]

st.set_page_config(page_title="ScholarAI", page_icon=str(ROOT / "assets" / "scholarai.svg"),
                   layout="wide", initial_sidebar_state="expanded")
apply_theme()


def pipeline() -> Pipeline:
    if "pipeline" not in st.session_state:
        with st.spinner("Loading the local embedding model…"):
            st.session_state.pipeline = Pipeline.create()
    return st.session_state.pipeline


def get_provider() -> GroqProvider | None:
    st.session_state.provider_error = None
    if not settings.groq_api_key:
        return None
    try:
        return GroqProvider(settings.groq_api_key, settings.llm_model,
            timeout=settings.llm_timeout_seconds, max_tokens=settings.max_answer_tokens,
            max_context_chars=settings.max_context_chars,
            max_question_chars=settings.max_question_chars,
            requests_per_minute=settings.app_requests_per_minute)
    except Exception as exc:
        st.session_state.provider_error = str(exc)
        return None


def source_list(message: dict) -> list[RetrievedChunk]:
    values = message.get("sources", [])
    return [source_from_payload(item) if isinstance(item, dict) else item for item in values]


def initialize_conversation() -> None:
    if "chat" not in st.session_state:
        st.session_state.chat = []
    if "question_answers" not in st.session_state:
        st.session_state.question_answers = {}


def begin_conversation() -> None:
    st.session_state.chat = []


def reserve_session_requests(count: int = 1) -> bool:
    """Reserve a bounded number of generation calls for this user session."""
    if settings.deployment_mode != "cloud":
        return True
    now = time.time()
    window = settings.cloud_session_window_minutes * 60
    calls = reserve_session_timestamps(st.session_state.get("api_call_timestamps", []), now, count,
        settings.cloud_session_requests, window)
    if calls is None:
        return False
    st.session_state.api_call_timestamps = calls
    return True


def _source_document_id(source) -> str | None:
    if isinstance(source, dict):
        return source.get("document_id")
    return getattr(getattr(source, "chunk", None), "document_id", None)


def release_document_results(document_id: str) -> None:
    """Drop cached citation excerpts and generated answers that reference a removed document."""
    answers = st.session_state.question_answers
    answers.pop(document_id, None)
    for bank_id, bank_answers in list(answers.items()):
        answers[bank_id] = {qid: item for qid, item in bank_answers.items()
            if not any(_source_document_id(source) == document_id for source in item.get("sources", []))}
    for message in st.session_state.chat:
        if "sources" in message:
            message["sources"] = [source for source in message["sources"]
                if _source_document_id(source) != document_id]
        details = message.get("details", {})
        if "raw_retrieved" in details:
            details["raw_retrieved"] = [source for source in details["raw_retrieved"]
                if _source_document_id(source) != document_id]


def navigate(label: str) -> None:
    st.session_state.active_page = label


def sidebar(rag: Pipeline) -> str:
    brand()
    if st.session_state.pop("pending_new_conversation", False):
        begin_conversation()
    active = st.session_state.get("active_page", "Overview")
    status = ("Groq configured · reachability checked when generating" if settings.groq_api_key
              else "Retrieval-only · add Groq key to enable generation")
    st.sidebar.caption(status)
    st.sidebar.markdown("<div class='page-kicker'>STUDY</div>", unsafe_allow_html=True)
    for label in PRIMARY_NAV:
        st.sidebar.button(label, key=f"nav-{label}", type="primary" if active == label else "secondary",
                          width="stretch", on_click=navigate, args=(label,))
    st.sidebar.markdown("<div class='page-kicker' style='margin-top:1rem'>TOOLS</div>", unsafe_allow_html=True)
    for label in SECONDARY_NAV:
        st.sidebar.button(label, key=f"nav-{label}", type="primary" if active == label else "secondary",
                          width="stretch", on_click=navigate, args=(label,))
    st.sidebar.divider()
    st.sidebar.caption("Documents and study history remain in this browser session only.")
    return st.session_state.get("active_page", active)


try:
    rag = pipeline()
except Exception as exc:
    st.error("ScholarAI could not load its embedding model. Check the deployment logs and model download access, then restart the app.")
    st.info("The first run requires a one-time, no-cost download of the embedding model. Check your connection and restart the app.")
    st.stop()

initialize_conversation()
active = sidebar(rag)
provider = get_provider()
if "active_page" not in st.session_state:
    st.session_state.active_page = active
    active = "Overview"

if active == "Overview":
    page_heading("Your study workspace", "Pick up where you left off, or bring your course material into one searchable workspace.")
    docs = list(rag.documents.values())
    question_count = sum(len(extract_questions(p.text for p in d.pages)) for d in docs if d.role == "Question Bank")
    metric_cols = st.columns(5)
    for col, label, value in zip(metric_cols,
        ("Documents", "Pages indexed", "Indexed chunks", "Chat turns this session", "Bank questions"),
        (len(docs), sum(d.page_end - d.page_start + 1 for d in docs), rag.store.vector_count, len(st.session_state.chat) // 2, question_count)):
        col.metric(label, value)
    left, right = st.columns([1.45, 1])
    with left:
        st.markdown("### Recent documents")
        if docs:
            st.dataframe(pd.DataFrame([{"Document": d.name, "Role": d.role,
                "Pages": f"{d.page_start}–{d.page_end}", "Chunks": len(d.chunks),
                "Added": d.created_at[:10] if d.created_at else "This session", "Status": "Ready"} for d in docs[-6:][::-1]]),
                hide_index=True, width="stretch")
        else:
            st.info("Your library is empty. Add a textbook, lecture notes, or question bank to get started.")
            if st.button("Add your first document", type="primary"):
                navigate("My Library"); st.rerun()
        st.markdown("### Continue studying")
        recent = [m for m in st.session_state.chat if m.get("role") == "user"][-4:]
        if recent:
            for item in recent:
                st.markdown(f"**{item['content'][:100]}**")
        else:
            st.caption("Your current session's questions will appear here.")
    with right:
        st.markdown("### Quick access")
        st.write("Search your references, work through exam questions, or build a focused summary.")
        for label, desc in [("Ask ScholarAI", "Get answers with page-level sources"),
                             ("Question Bank", "Select questions and draft evidence-based answers"),
                             ("Smart Summarizer", "Summarize a topic or a short page range")]:
            if st.button(f"{label}  ·  {desc}", key=f"quick-{label}", width="stretch"):
                navigate(label); st.rerun()

elif active == "My Library":
    page_heading("My Library", "Keep textbooks, notes, syllabi, and question banks organized and ready for grounded search.")
    st.info("Documents, indexes, chats and generated answers are held in this user session only. They may be lost after refresh, disconnect or server restart.")
    if st.session_state.pop("reset_document_uploads", False):
        st.session_state.pop("document_uploads", None)
    for level, message in st.session_state.pop("library_notices", []):
        getattr(st, level)(message)
    files = st.file_uploader("Drop PDFs here or browse", type=["pdf"], accept_multiple_files=True,
        key="document_uploads",
        max_upload_size=settings.max_upload_mb,
        help=f"PDF only · up to {settings.max_upload_mb} MB and {settings.max_pdf_pages:,} pages per file.")
    role = st.selectbox("Default role for new files", ROLES)
    ranges: dict[int, tuple[int, int]] = {}
    infos: dict[int, object] = {}
    for index, file in enumerate(files or []):
        if file.size > settings.max_upload_mb * MIB:
            st.error(f"{file.name}: this file exceeds the {settings.max_upload_mb} MB limit.")
            continue
        try:
            info = inspect_pdf(file.getbuffer(), file.name)
            infos[index] = info
            if info.page_count > settings.max_pdf_pages:
                st.error(f"{file.name}: {info.page_count:,} pages exceeds the {settings.max_pdf_pages:,}-page limit.")
                continue
            st.caption(f"{file.name} · {file.size / MIB:.1f} MB · {info.page_count:,} pages")
            if st.checkbox("Choose page range", key=f"range-enabled-{index}-{info.document_id}"):
                a, b = st.columns(2)
                first = a.number_input("First page", 1, info.page_count, 1, key=f"range-start-{index}-{info.document_id}")
                last = b.number_input("Last page", 1, info.page_count, info.page_count, key=f"range-end-{index}-{info.document_id}")
                ranges[index] = (int(first), int(last))
            else:
                ranges[index] = (1, info.page_count)
            if is_large_document(file.size, info.page_count):
                free = available_memory_bytes()
                needed = estimate_required_memory(file.size, ranges[index][1] - ranges[index][0] + 1)
                if free is None:
                    st.warning(f"Could not read available RAM. Estimated working set: {needed / MIB:.0f} MB.")
                else:
                    st.caption(f"Available memory {free / MIB:.0f} MB · estimated working set {needed / MIB:.0f} MB")
        except (PDFProcessingError, ValueError) as exc:
            st.error(f"{file.name}: {exc}")
    if st.button("Add to library", type="primary", disabled=not files, width="content"):
        did_index_or_reuse = False
        notices = []
        for index, file in enumerate(files or []):
            if index not in infos or index not in ranges:
                continue
            try:
                info = infos[index]
                first, last = ranges[index]
                if first > last:
                    st.error(f"{file.name}: choose a first page that is no later than the last page.")
                    continue
                free = available_memory_bytes()
                needed = estimate_required_memory(file.size, last - first + 1)
                if is_large_document(file.size, info.page_count) and free is not None and free < needed:
                    st.error(f"{file.name}: available RAM is below the estimated working set. Select fewer pages or free memory, then retry.")
                    continue
                progress = st.progress(0.0, text=f"Preparing {file.name}")
                def update(value: dict) -> None:
                    done, total = value["pages_processed"], max(1, value["total_pages"])
                    progress.progress(done / total, text=(f"{value['stage']} · pages {done}/{total} · "
                        f"{value['chunks_generated']} chunks · {value['embeddings_created']} embeddings"))
                scope_id = info.document_id if first == 1 and last == info.page_count else f"{info.document_id}-p{first}-{last}"
                existed = scope_id in rag.documents
                if existed:
                    did_index_or_reuse = True
                    notices.append(("info", f"{file.name}: already indexed in this session; existing vectors reused."))
                    continue
                record = rag.ingest(file.name, file.getbuffer(), role, page_start=first,
                                    page_end=last, progress_callback=update)
                progress.empty()
                did_index_or_reuse = True
                notices.append(("success", f"{record.name}: ready · {last-first+1} pages · {len(record.chunks)} chunks"))
            except (PDFProcessingError, ValueError) as exc:
                notices.append(("error", f"{file.name}: {exc}"))
            except MemoryError:
                notices.append(("error", f"{file.name}: indexing ran out of memory. Try a smaller page range and close other applications."))
        if did_index_or_reuse:
            st.session_state.library_notices = notices
            st.session_state.reset_document_uploads = True
            st.rerun()
        else:
            for level, message in notices:
                getattr(st, level)(message)
    st.divider()
    if rag.documents:
        col_search, col_role = st.columns([2, 1])
        query = col_search.text_input("Search documents", placeholder="Search by filename…")
        role_filter = col_role.selectbox("Role", ["All roles"] + ROLES)
        selected_docs = [(doc_id, doc) for doc_id, doc in rag.documents.items()
                         if (not query or query.casefold() in doc.name.casefold())
                         and (role_filter == "All roles" or role_filter == doc.role)]
        for doc_id, doc in selected_docs:
            with st.container(border=True):
                a, b, c = st.columns([4, 2, 1])
                a.markdown(f"**{doc.name}**  \n{doc.page_start}–{doc.page_end} of {doc.page_count} pages · {doc.size_bytes / MIB:.1f} MB · {len(doc.chunks)} chunks · Added {doc.created_at[:10] if doc.created_at else 'this session'}")
                new_role = b.selectbox("Document role", ROLES, index=ROLES.index(doc.role), key=f"role-{doc_id}")
                if new_role != doc.role:
                    rag.set_role(doc_id, new_role); st.rerun()
                if c.button("Remove", key=f"remove-{doc_id}"):
                    st.session_state.confirm_remove = doc_id
                    st.rerun()
        if st.session_state.get("confirm_remove"):
            doc_id = st.session_state.confirm_remove
            if doc_id in rag.documents:
                name = rag.documents[doc_id].name
                st.warning(f"Remove **{name}** and its extracted text, chunks and index from this session?")
                yes, no = st.columns(2)
                if yes.button("Confirm removal", type="primary"):
                    rag.remove(doc_id); release_document_results(doc_id)
                    st.session_state.pop("confirm_remove", None); st.rerun()
                if no.button("Cancel removal"):
                    st.session_state.pop("confirm_remove", None); st.rerun()
        st.divider()
        if st.button("Clear all session documents", key="clear-session-documents"):
            st.session_state.confirm_clear_workspace = True
        if st.session_state.get("confirm_clear_workspace"):
            st.warning("Clear all documents, citations, chat history, and generated question answers from this session?")
            yes, no = st.columns(2)
            if yes.button("Confirm clear workspace", type="primary"):
                for document_id in list(rag.documents):
                    rag.remove(document_id)
                st.session_state.question_answers.clear()
                st.session_state.chat.clear()
                st.session_state.confirm_clear_workspace = False
                st.session_state.reset_document_uploads = True
                st.rerun()
            if no.button("Keep workspace"):
                st.session_state.confirm_clear_workspace = False
                st.rerun()
    else:
        st.info("No PDFs yet. Uploaded files will appear here after indexing.")

elif active == "Ask ScholarAI":
    page_heading("Ask ScholarAI", "Ask course questions and verify every answer against the documents you select.")
    if settings.groq_api_key and provider:
        st.markdown('<span class="status-pill">Groq configured · live availability is checked on each request</span>', unsafe_allow_html=True)
    elif settings.groq_api_key:
        st.warning(f"Groq is configured but could not be initialized: {st.session_state.get('provider_error', 'check the local configuration')}.")
    else:
        st.info("Retrieval-only mode: answers show relevant passages without sending data to a generation API.")
    options = {doc_id: doc.name for doc_id, doc in rag.documents.items() if doc.role != "Question Bank"}
    if not options:
        st.info("Add a textbook, notes, or syllabus in **My Library** to begin. Question banks are not used as answer evidence.")
    else:
        top_a, top_b, top_c = st.columns([2, 2, 1])
        selected = top_a.multiselect("Reference documents", options.keys(), default=list(options), format_func=lambda k: options[k])
        answer_style = top_b.selectbox("Answer format", ANSWER_STYLES,
                                      index=ANSWER_STYLES.index(st.session_state.get("answer_style", "Detailed explanation")))
        st.session_state.answer_style = answer_style
        if top_c.button("New conversation", width="stretch"):
            st.session_state.pending_new_conversation = True
            st.rerun()
        initialize_conversation()
        for i, message in enumerate(st.session_state.chat):
            with st.chat_message(message["role"]):
                if message["role"] == "assistant":
                    st.caption("AI answer" if message.get("mode") == "groq" else "Retrieved evidence · no generated answer")
                st.markdown(message["content"])
                if message.get("warning"):
                    st.warning(message["warning"])
                citations(source_list(message), f"chat-{i}")
                if message["role"] == "assistant":
                    with st.expander("Copy answer"):
                        st.code(message["content"], language=None)
        if not st.session_state.chat:
            st.markdown("### Start with a question")
            suggestions = ["Summarize the main ideas in my selected sources.",
                           "Explain a difficult concept in beginner-friendly terms.",
                           "What evidence do my documents give about the selected topic?"]
            cols = st.columns(3)
            for col, suggestion in zip(cols, suggestions):
                if col.button(suggestion, key=f"suggest-{suggestion}", width="stretch"):
                    st.session_state.pending_prompt = suggestion
        prompt = st.chat_input("Ask a question about your selected references", max_chars=settings.max_question_chars)
        prompt = prompt or st.session_state.pop("pending_prompt", None)
        if prompt:
            if provider and not reserve_session_requests():
                st.warning(f"This session has reached {settings.cloud_session_requests} Groq requests per {settings.cloud_session_window_minutes} minutes. Please wait or use retrieval-only mode.")
            else:
                user_message = {"role": "user", "content": prompt}
                st.session_state.chat.append(user_message)
                history = [m for m in st.session_state.chat[:-1] if m.get("role") in ("user", "assistant")]
                with st.spinner("Searching your selected sources and drafting an answer…"):
                    answer, diagnostics = rag.answer(prompt, set(selected), provider, answer_style, history,
                        top_k=min(int(st.session_state.get("top_k", settings.top_k)), settings.max_top_k))
                assistant_message = {"role": "assistant", "content": answer.text, "sources": answer.sources,
                    "warning": answer.warning, "mode": answer.mode,
                    "details": {**diagnostics, **answer.details, "citations_valid": answer.citations_valid}}
                st.session_state.chat.append(assistant_message)
                st.rerun()
        if st.session_state.chat:
            last_answer = next((m for m in reversed(st.session_state.chat) if m.get("role") == "assistant"), None)
            if last_answer:
                st.download_button("Download latest answer (.md)", last_answer["content"],
                    file_name="scholarai_answer.md", mime="text/markdown")
            if st.button("Clear this conversation"):
                st.session_state.confirm_clear_current = True
            if st.session_state.get("confirm_clear_current"):
                st.warning("Clear the chat history in this session?")
                confirm, cancel = st.columns(2)
                if confirm.button("Confirm clear chat", type="primary"):
                    st.session_state.chat = []
                    st.session_state.confirm_clear_current = False
                    st.rerun()
                if cancel.button("Keep conversation"):
                    st.session_state.confirm_clear_current = False
                    st.rerun()

elif active == "Question Bank":
    page_heading("Question Bank", "Filter, edit, and answer exam questions using selected textbook evidence.")
    banks = {doc_id: doc.name for doc_id, doc in rag.documents.items() if doc.role == "Question Bank"}
    refs = {doc_id: doc.name for doc_id, doc in rag.documents.items() if doc.role != "Question Bank"}
    if not banks:
        st.info("No question bank is in your library yet. Set a document's role to Question Bank.")
    elif not refs:
        st.info("Add at least one textbook or reference in My Library before generating answers.")
    else:
        bank_id = st.selectbox("Question bank", banks, format_func=lambda key: banks[key])
        ref_ids = st.multiselect("Reference evidence", refs.keys(), default=list(refs), format_func=lambda key: refs[key])
        bank = rag.documents[bank_id]
        questions = extract_questions(page.text for page in bank.pages)
        completed = st.session_state.question_answers.setdefault(bank_id, {})
        if not questions:
            st.warning("No numbered questions were recognized. You can edit the source PDF or try a clearer text-based copy.")
        else:
            modules = sorted({q.module for q in questions if q.module}, key=lambda x: int(x))
            f1, f2, f3 = st.columns([1, 1, 2])
            module = f1.selectbox("Module", ["All"] + modules)
            marks_values = sorted({q.marks for q in questions if q.marks})
            marks_filter = f2.selectbox("Marks", ["All"] + marks_values)
            search = f3.text_input("Search questions", placeholder="Filter by question text…")
            filtered = questions if module == "All" else select_module(questions, module)
            if marks_filter != "All":
                filtered = [q for q in filtered if q.marks == marks_filter]
            if search:
                filtered = [q for q in filtered if search.casefold() in q.text.casefold()]
            rows = [{"Select": False, "ID": q.question_id, "Module": q.module or "—",
                     "Marks": q.marks or "—", "Question": q.text,
                     "Status": "Completed" if q.question_id in completed else "Not answered"} for q in filtered]
            st.caption(f"{len(filtered)} questions · {len(completed)} answered")
            st.caption(f"At most {settings.max_question_batch} answers are generated per batch in this deployment.")
            edited = st.data_editor(pd.DataFrame(rows), hide_index=True, width="stretch",
                disabled=["ID", "Module", "Status"], key=f"bank-table-{bank_id}-{module}-{marks_filter}-{search}",
                column_config={"Question": st.column_config.TextColumn("Question", width="large"),
                               "Status": st.column_config.TextColumn("Status", width="small")})
            if st.button("Generate selected answers", type="primary", disabled=not ref_ids or not edited["Select"].any()):
                chosen = edited[edited["Select"]].to_dict("records")
                if len(chosen) > settings.max_question_batch:
                    st.error(f"Select no more than {settings.max_question_batch} questions in one batch.")
                    st.stop()
                if provider and not reserve_session_requests(len(chosen)):
                    st.error(f"This batch exceeds the remaining session allowance of {settings.cloud_session_requests} Groq requests per {settings.cloud_session_window_minutes} minutes. Reduce the batch or wait for the limit to reset.")
                    st.stop()
                meter = st.progress(0.0, text="Preparing answers")
                for idx, row in enumerate(chosen, 1):
                    qid = str(row["ID"])
                    mark_value = None if pd.isna(row["Marks"]) or row["Marks"] == "—" else int(row["Marks"])
                    meter.progress((idx - 1) / len(chosen), text=f"Processing {qid} · {idx}/{len(chosen)}")
                    failure = None
                    try:
                        answer, _ = rag.answer(str(row["Question"]), set(ref_ids), provider,
                            f"{mark_value}-mark answer" if mark_value else "Exam-oriented answer",
                            top_k=int(st.session_state.get("top_k", settings.top_k)))
                        status = "Completed" if answer.sources else "Insufficient evidence"
                    except Exception as exc:
                        failure = str(exc)
                        status = "Failed"
                        st.error(f"{qid} could not be answered. Continue with the remaining questions.")
                        with st.expander(f"Technical details for {qid}"):
                            st.code(failure)
                        from rag.models import Answer
                        answer = Answer("Answer generation failed. Check the diagnostic details and retry.")
                    payload = {"question_id": qid, "marks": mark_value or "unspecified",
                        "question": str(row["Question"]), "answer": answer.text, "status": status,
                        "sources": [source_payload(s) for s in answer.sources], "warning": answer.warning,
                        "diagnostic": failure}
                    completed[qid] = payload
                meter.progress(1.0, text=f"Finished {len(chosen)} selected answer(s)")
                st.rerun()
            if completed:
                st.markdown("### Generated answers")
                choices = list(completed)
                selected_qid = st.selectbox("Open an answer", choices,
                    format_func=lambda key: f"{key} · {completed[key]['status']}")
                item = completed[selected_qid]
                st.markdown(f"#### {selected_qid} · {item.get('marks', 'unspecified')} marks")
                st.markdown(f"**Question**  \n{item['question']}")
                st.markdown(item["answer"])
                if item.get("warning"):
                    st.warning(item["warning"])
                citations([source_from_payload(s) for s in item.get("sources", [])])
                export_items = [{**v, "sources": [source_from_payload(s) for s in v.get("sources", [])]}
                                for v in completed.values()]
                st.download_button("Export saved answers (.md)", answers_to_markdown(export_items),
                    file_name="scholarai_answers.md", mime="text/markdown")

elif active == "Smart Summarizer":
    page_heading("Smart Summarizer", "Create a focused study summary with a clearly defined topic or page range.")
    docs = {doc_id: doc.name for doc_id, doc in rag.documents.items() if doc.role != "Question Bank"}
    if not docs:
        st.info("Add a reference document to My Library before creating a summary.")
    else:
        doc_id = st.selectbox("Reference document", docs, format_func=lambda key: docs[key])
        record = rag.documents[doc_id]
        scope = st.radio("Summary scope", ["Topic", "PDF page range"], horizontal=True)
        fmt = st.selectbox("Summary format", ["Exam-oriented summary", "Concise overview", "Key concepts and definitions", "Revision notes"])
        if scope == "Topic":
            topic = st.text_input("Topic or chapter heading", placeholder="For example: software process models")
            if st.button("Create topic summary", type="primary", disabled=not topic):
                with st.spinner("Finding relevant passages and preparing the summary…"):
                    if provider and not reserve_session_requests():
                        st.warning(f"This session has reached {settings.cloud_session_requests} Groq requests per {settings.cloud_session_window_minutes} minutes.")
                        result = None
                    else:
                        result = summarize_topic(topic, rag.embedder, rag.store, {doc_id}, provider,
                            top_k=min(int(st.session_state.get("top_k", settings.top_k)), settings.max_top_k), style=fmt)
                if result is None:
                    st.stop()
                st.markdown("### Summary"); st.markdown(result.text)
                if result.warning: st.warning(result.warning)
                citations(result.sources)
                st.download_button("Download summary (.md)", result.text, file_name="scholarai_summary.md")
        else:
            a, b = st.columns(2)
            first = a.number_input("First PDF page", record.page_start, record.page_end, record.page_start)
            last = b.number_input("Last PDF page", record.page_start, record.page_end, min(record.page_end, record.page_start + 2))
            st.caption(f"Scope: PDF pages {first}–{last} in {record.name}; one request covers up to 20 pages.")
            if st.button("Create page-range summary", type="primary", disabled=last < first):
                with st.spinner("Preparing selected page excerpts…"):
                    if provider and not reserve_session_requests():
                        st.warning(f"This session has reached {settings.cloud_session_requests} Groq requests per {settings.cloud_session_window_minutes} minutes.")
                        result = None
                    else:
                        result = summarize_pages(record.pages, int(first), int(last), provider, style=fmt)
                if result is None:
                    st.stop()
                st.markdown("### Summary"); st.markdown(result.text)
                if result.warning: st.warning(result.warning)
                citations(result.sources)
                st.download_button("Download summary (.md)", result.text, file_name="scholarai_summary.md")

elif active == "Developer Lab":
    page_heading("Developer Lab", "Inspect how ScholarAI turns a PDF into retrieved evidence and a cited response.", "LEARNING & DIAGNOSTICS")
    stages = ["PDF extraction", "Chunking", "Embedding generation", "Vector indexing", "Query embedding",
              "Semantic retrieval", "Context construction", "LLM generation", "Citation validation"]
    descriptions = ["Read selectable text and preserve original PDF page numbers.",
        "Split text into token-aware overlapping passages.", "Create local MiniLM vectors in bounded CPU batches.",
        "Store normalized vectors in document-scoped FAISS indexes.", "Encode the question with the same embedding model.",
        "Search only the reference documents selected by the learner.", "Assemble the passages returned by the retriever.",
        "Optionally call Groq; otherwise return clearly labeled retrieved excerpts.",
        "Check generated source IDs against retrieved context."]
    for i, (stage, explanation) in enumerate(zip(stages, descriptions), 1):
        st.markdown(f"**{i}. {stage}**  \n{explanation}")
    st.divider()
    c1, c2, c3 = st.columns(3)
    c1.metric("Embedding model", settings.embedding_model)
    c2.metric("Vector dimensions", rag.embedder.dimension)
    c3.metric("Indexed vectors", rag.store.vector_count)
    st.caption(f"Chunk target: {settings.chunk_tokens} tokens · overlap: {settings.chunk_overlap} · retrieval top-k: {st.session_state.get('top_k', settings.top_k)} · relevance floor: {settings.min_relevance_score:.2f} · provider: {'Groq configured' if provider else 'Retrieval-only'}")
    for doc in rag.documents.values():
        with st.expander(f"{doc.name} · {len(doc.pages)} text pages · {len(doc.chunks)} chunks"):
            st.markdown("**Extracted text sample**")
            if doc.pages: st.text(doc.pages[0].text[:2500])
            for chunk in doc.chunks[:3]:
                st.markdown(f"**{chunk.chunk_id} · PDF page {chunk.page_number} · {chunk.token_count} tokens**")
                st.write(chunk.text)
    for idx, message in enumerate(st.session_state.chat):
        if message.get("role") == "assistant":
            with st.expander(f"Answer diagnostics · turn {idx + 1}"):
                st.json(message.get("details", {}))
                st.write(f"Citation validation: {'passed' if message.get('details', {}).get('citations_valid', True) else 'needs review'}")
                for source in message.get("details", {}).get("raw_retrieved", []):
                    if isinstance(source, dict):
                        source = source_from_payload(source)
                    st.markdown(f"**{source.chunk.document_name} · page {source.chunk.page_number} · score {source.score:.3f}**")
                    st.write(source.chunk.text)

elif active == "Settings":
    page_heading("Settings", "Choose study defaults and review the privacy and storage behavior for this workspace.", "PREFERENCES")
    st.markdown("### Study defaults")
    current_top_k = min(int(st.session_state.get("top_k", settings.top_k)), settings.max_top_k)
    st.session_state.top_k = st.slider("Retrieved passages per question", 1, settings.max_top_k, current_top_k)
    st.session_state.answer_style = st.selectbox("Default answer format", ANSWER_STYLES,
        index=ANSWER_STYLES.index(st.session_state.get("answer_style", "Detailed explanation")))
    st.markdown("### Models and limits")
    st.write(f"Embeddings: `{settings.embedding_model}` · CPU · no per-request cost")
    st.write(f"Answer generation: {'Groq configured; request reachability is checked when you ask' if settings.groq_api_key else 'Retrieval-only; no API key configured'}")
    st.write(f"PDF limit: {settings.max_upload_mb} MB · {settings.max_pdf_pages:,} pages per file · {settings.max_documents} documents / {settings.max_session_bytes // MIB} MB / {settings.max_session_pages:,} pages per session")
    st.write(f"Embedding batch: {settings.embedding_batch_limits[0]} chunks · model batch {settings.embedding_batch_limits[1]}")
    if settings.deployment_mode == "cloud":
        st.write(f"Cloud generation cap: {settings.cloud_session_requests} requests per {settings.cloud_session_window_minutes} minutes per session · {settings.max_question_batch} questions per batch · {settings.max_question_chars:,}-character question · {settings.max_context_chars:,} context characters · {settings.max_answer_tokens} output tokens")
    st.write("Storage: session-only in both local and cloud deployments. Refreshing, disconnecting or restarting may clear documents and study history.")
    st.write("Theme: light. A dark theme is not enabled until it can be maintained consistently across Streamlit controls.")

else:
    page_heading("About ScholarAI", "An academic assistant that finds relevant evidence in course material and helps explain it.", "PROJECT")
    st.markdown("### Your intelligent study companion")
    st.write("ScholarAI uses retrieval-augmented generation to find relevant PDF passages before drafting an answer. Text extraction, MiniLM embeddings and FAISS retrieval run on the server hosting the app. Groq is optional; without it, the app presents retrieved excerpts and clearly labels retrieval-only mode.")
    st.markdown("### Privacy and cost")
    st.write("Uploaded PDFs are transmitted to and processed on the app server. Documents, extracted text, indexes, chats, summaries and generated answers are held in Streamlit session memory and are not intentionally saved permanently by ScholarAI. Session data may be lost after a refresh, disconnect or server restart. When Groq is configured, user questions and relevant retrieved passages are sent to Groq. Groq and the hosting provider have their own data handling and retention policies; review them before uploading sensitive material. There is no paid fallback.")
    st.markdown("### Current limits")
    st.write("Scanned PDFs need OCR; page labels are PDF page numbers; question extraction is rule-based; page-range summaries are limited to 20 pages per request; citations identify retrieved evidence but do not prove every claim.")
