import socket
import threading
import sys
import os
import gzip

def handle_client(client_socket, files_dir):
    with client_socket:
        while True:  # persistent connection
            data = b""
            while b"\r\n\r\n" not in data:
                part = client_socket.recv(1024)
                if not part:
                    return
                data += part

            # decode header & split
            try:
                lines = data.decode(errors="ignore").split("\r\n")
                method, path, *_ = lines[0].split()
            except:
                client_socket.sendall(b"HTTP/1.1 400 Bad Request\r\n\r\n")
                return

            # parse headers
            headers = {}
            for line in lines[1:]:
                if ":" in line:
                    k, v = line.split(":", 1)
                    headers[k.strip().lower()] = v.strip()

            # read request body if present
            content_length = int(headers.get("content-length", 0))
            if content_length > 0:
                body_start = data.find(b"\r\n\r\n") + 4
                body = data[body_start:body_start + content_length]
            else:
                body = b""

            # check if we should close the connection
            should_close = headers.get("connection", "").lower() == "close"
            connection_header = "Connection: close\r\n" if should_close else ""

            # === handle GET ===
            if method == "GET":
                if path == "/":
                    resp = f"HTTP/1.1 200 OK\r\n{connection_header}\r\n"
                    client_socket.sendall(resp.encode())

                elif path.startswith("/echo/"):
                    msg = path[len("/echo/"):]
                    accept_enc = headers.get("accept-encoding", "")
                    if "gzip" in accept_enc:
                        compressed = gzip.compress(msg.encode())
                        header = (
                            "HTTP/1.1 200 OK\r\n"
                            f"{connection_header}"
                            "Content-Encoding: gzip\r\n"
                            "Content-Type: text/plain\r\n"
                            f"Content-Length: {len(compressed)}\r\n"
                            "\r\n"
                        )
                        client_socket.sendall(header.encode() + compressed)
                    else:
                        resp = (
                            "HTTP/1.1 200 OK\r\n"
                            f"{connection_header}"
                            "Content-Type: text/plain\r\n"
                            f"Content-Length: {len(msg)}\r\n\r\n{msg}"
                        )
                        client_socket.sendall(resp.encode())

                elif path == "/user-agent":
                    agent = headers.get("user-agent", "")
                    resp = (
                        "HTTP/1.1 200 OK\r\n"
                        f"{connection_header}"
                        "Content-Type: text/plain\r\n"
                        f"Content-Length: {len(agent)}\r\n\r\n{agent}"
                    )
                    client_socket.sendall(resp.encode())

                elif path.startswith("/files/"):
                    fname = path[len("/files/"):]
                    fpath = os.path.join(files_dir, fname)
                    if os.path.isfile(fpath):
                        with open(fpath, "rb") as f:
                            content = f.read()
                        headers_resp = (
                            "HTTP/1.1 200 OK\r\n"
                            f"{connection_header}"
                            "Content-Type: application/octet-stream\r\n"
                            f"Content-Length: {len(content)}\r\n\r\n"
                        )
                        client_socket.sendall(headers_resp.encode() + content)
                    else:
                        resp = f"HTTP/1.1 404 Not Found\r\n{connection_header}\r\n"
                        client_socket.sendall(resp.encode())

                else:
                    resp = f"HTTP/1.1 404 Not Found\r\n{connection_header}\r\n"
                    client_socket.sendall(resp.encode())

            # === handle POST ===
            elif method == "POST" and path.startswith("/files/"):
                fname = path[len("/files/"):]
                fpath = os.path.join(files_dir, fname)
                with open(fpath, "wb") as f:
                    f.write(body)
                resp = f"HTTP/1.1 201 Created\r\n{connection_header}\r\n"
                client_socket.sendall(resp.encode())

            else:
                resp = f"HTTP/1.1 404 Not Found\r\n{connection_header}\r\n"
                client_socket.sendall(resp.encode())

            # check if we should close the connection
            if should_close:
                break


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