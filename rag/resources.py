"""Portable, dependency-free memory estimates for local document processing."""
from __future__ import annotations

import ctypes
import os
from config import settings

MIB = 1024 * 1024
GIB = 1024 * MIB


def available_memory_bytes() -> int | None:
    """Return currently available physical RAM where the platform exposes it."""
    try:
        if os.name == "nt":
            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
            status = MEMORYSTATUSEX()
            status.dwLength = ctypes.sizeof(status)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                return int(status.ullAvailPhys)
        else:
            pages = os.sysconf("SC_AVPHYS_PAGES")
            size = os.sysconf("SC_PAGE_SIZE")
            return int(pages * size)
    except (AttributeError, OSError, ValueError):
        return None
    return None


def estimate_required_memory(file_size_bytes: int, selected_pages: int) -> int:
    """Estimate additional per-import memory; current model RAM is reflected in available memory."""
    return max(128 * MIB, 128 * MIB + file_size_bytes * 2 + selected_pages * 64 * 1024)


def is_large_document(file_size_bytes: int, page_count: int) -> bool:
    size_threshold = min(25, max(1, settings.max_upload_mb // 2)) * MIB
    page_threshold = min(300, max(50, settings.max_pdf_pages // 2))
    return file_size_bytes >= size_threshold or page_count >= page_threshold
