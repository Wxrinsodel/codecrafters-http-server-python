import socket
import threading
import sys
import os
import gzip
import io

def handle_client(client_socket, files_dir):
    with client_socket:
        data = client_socket.recv(1024)
        if not data:
            return

        lines = data.decode().split("\r\n")
        method, path, *_ = lines[0].split()

        # --- Parse headers ---
        headers = {}
        for h in lines[1:]:
            if ":" in h:
                k, v = h.split(":", 1)
                headers[k.strip().lower()] = v.strip()

        # --- Handle multiple encodings ---
        accept_encoding = headers.get("accept-encoding", "")
        encodings = [e.strip().lower() for e in accept_encoding.split(",") if e.strip()]
        use_gzip = "gzip" in encodings

        # --- GET requests ---
        if method == "GET":
            if path == "/":
                client_socket.sendall(b"HTTP/1.1 200 OK\r\n\r\n")

            elif path.startswith("/echo/"):
                msg = path[len("/echo/"):]

                body_bytes = msg.encode()
                if use_gzip:
                    # gzip compress body
                    buf = io.BytesIO()
                    with gzip.GzipFile(fileobj=buf, mode="wb") as gz:
                        gz.write(body_bytes)
                    compressed_body = buf.getvalue()

                    resp_headers = [
                        "HTTP/1.1 200 OK",
                        "Content-Type: text/plain",
                        "Content-Encoding: gzip",
                        f"Content-Length: {len(compressed_body)}",
                        "\r\n"
                    ]
                    header_blob = "\r\n".join(resp_headers).encode()
                    client_socket.sendall(header_blob + compressed_body)
                else:
                    resp = (
                        f"HTTP/1.1 200 OK\r\n"
                        f"Content-Type: text/plain\r\n"
                        f"Content-Length: {len(body_bytes)}\r\n"
                        f"\r\n"
                    ).encode() + body_bytes
                    client_socket.sendall(resp)

            elif path == "/user-agent":
                agent = headers.get("user-agent", "")
                body_bytes = agent.encode()
                if use_gzip:
                    buf = io.BytesIO()
                    with gzip.GzipFile(fileobj=buf, mode="wb") as gz:
                        gz.write(body_bytes)
                    compressed_body = buf.getvalue()

                    resp_headers = [
                        "HTTP/1.1 200 OK",
                        "Content-Type: text/plain",
                        "Content-Encoding: gzip",
                        f"Content-Length: {len(compressed_body)}",
                        "\r\n"
                    ]
                    header_blob = "\r\n".join(resp_headers).encode()
                    client_socket.sendall(header_blob + compressed_body)
                else:
                    resp = (
                        f"HTTP/1.1 200 OK\r\n"
                        f"Content-Type: text/plain\r\n"
                        f"Content-Length: {len(body_bytes)}\r\n"
                        f"\r\n"
                    ).encode() + body_bytes
                    client_socket.sendall(resp)

            elif path.startswith("/files/"):
                fname = path[len("/files/"):]
                fpath = os.path.join(files_dir, fname)
                if os.path.isfile(fpath):
                    with open(fpath, "rb") as f:
                        content = f.read()

                    # (ไม่ต้อง gzip ใน /files/ ตามโจทย์ก่อน)
                    resp_headers = [
                        "HTTP/1.1 200 OK",
                        "Content-Type: application/octet-stream",
                        f"Content-Length: {len(content)}",
                        "\r\n"
                    ]
                    client_socket.sendall("\r\n".join(resp_headers).encode() + content)
                else:
                    client_socket.sendall(b"HTTP/1.1 404 Not Found\r\n\r\n")

            else:
                client_socket.sendall(b"HTTP/1.1 404 Not Found\r\n\r\n")

        # --- POST requests ---
        elif method == "POST" and path.startswith("/files/"):
            fname = path[len("/files/"):]
            content_length = int(headers.get("content-length", 0))

            body_index = data.find(b"\r\n\r\n") + 4
            body = data[body_index:body_index + content_length]

            fpath = os.path.join(files_dir, fname)
            with open(fpath, "wb") as f:
                f.write(body)
            client_socket.sendall(b"HTTP/1.1 201 Created\r\n\r\n")

        else:
            client_socket.sendall(b"HTTP/1.1 404 Not Found\r\n\r\n")

def main():
    files_dir = sys.argv[2] if len(sys.argv) > 2 and sys.argv[1] == "--directory" else "/tmp"
    if not os.path.isdir(files_dir):
        os.makedirs(files_dir)

    server = socket.create_server(("localhost", 4221))
    print("Server running on localhost:4221")

    while True:
        client, _ = server.accept()
        threading.Thread(target=handle_client, args=(client, files_dir)).start()

if __name__ == "__main__":
    main()
