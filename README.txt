TRINH THAM - MULTIPLAYER
Requires Python 3, no extra packages.
Run: python server.py
Open http://localhost:8000 on the host computer. For devices on the same Wi-Fi, open http://HOST_LAN_IP:8000 (allow port 8000 through the host firewall). One player creates a room, others enter the same address and room code. 3-10 players. For remote play, deploy server.py and index.html together on a Python hosting service that supports a persistent process and public HTTP port; use its HTTPS URL. PORT environment variable supported. Rooms are in memory and reset when server restarts. Single server process only. This is a prototype, not a hardened public service. Do not use sensitive data. Host controls rounds; roles and votes are private until reveal.
