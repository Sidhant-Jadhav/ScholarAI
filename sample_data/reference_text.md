# Sample Computer Networks Notes (original synthetic content)

## Page 1 — Packet structure
A network packet is a formatted unit of data carried by a packet-switched network. A packet commonly contains a header and a payload. The header includes control information such as source and destination addresses, while the payload contains data from an upper layer. The exact fields depend on the network protocol.

## Page 2 — Routing
Routing selects a path that forwards packets from a source network to a destination network. A link-state routing protocol lets routers build a view of network topology and calculate a shortest path. A distance-vector protocol instead exchanges route distance information with neighboring routers. Both approaches can converge after network changes, but their information and computation patterns differ.

## Page 3 — Transport services
Transmission Control Protocol (TCP) establishes a connection using a three-way handshake: SYN, SYN-ACK, and ACK. This exchange synchronizes sequence numbers before application data is sent. User Datagram Protocol (UDP) does not establish a connection with this handshake and provides a simpler datagram service.
