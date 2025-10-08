import socket
import threading
import sys
import os
import gzip

def handle_client(client_socket, files_dir):
    with client_socket:
        while True:
            try:
                data = b""
                while b"\r\n\r\n" not in data:
                    part = client_socket.recv(1024)
                    if not part:
                        return
                    data += part

                lines = data.decode(errors="ignore").split("\r\n")
                if len(lines) < 1:
                    continue

                # parse request line
                try:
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

                # check for explicit Connection: close
                close_after_response = headers.get("connection", "").lower() == "close"

                # handle GET requests
                if method == "GET":
                    if path == "/":
                        client_socket.sendall(b"HTTP/1.1 200 OK\r\n\r\n")

                    elif path.startswith("/echo/"):
                        msg = path[len("/echo/"):]
                        accept_enc = headers.get("accept-encoding", "")
                        if "gzip" in accept_enc:
                            buf = io.BytesIO()
                            with gzip.GzipFile(fileobj=buf, mode="wb") as gz:
                                gz.write(msg.encode())
                            body_bytes = buf.getvalue()
                            resp = (
                                "HTTP/1.1 200 OK\r\n"
                                "Content-Type: text/plain\r\n"
                                "Content-Encoding: gzip\r\n"
                                f"Content-Length: {len(body_bytes)}\r\n"
                            )
                            if close_after_response:
                                resp += "Connection: close\r\n"
                            resp += "\r\n"
                            client_socket.sendall(resp.encode() + body_bytes)
                        else:
                            resp = (
                                f"HTTP/1.1 200 OK\r\n"
                                "Content-Type: text/plain\r\n"
                                f"Content-Length: {len(msg)}\r\n"
                            )
                            if close_after_response:
                                resp += "Connection: close\r\n"
                            resp += "\r\n" + msg
                            client_socket.sendall(resp.encode())

                    elif path == "/user-agent":
                        agent = headers.get("user-agent", "")
                        resp = (
                            f"HTTP/1.1 200 OK\r\n"
                            "Content-Type: text/plain\r\n"
                            f"Content-Length: {len(agent)}\r\n"
                        )
                        if close_after_response:
                            resp += "Connection: close\r\n"
                        resp += "\r\n" + agent
                        client_socket.sendall(resp.encode())

                    else:
                        client_socket.sendall(b"HTTP/1.1 404 Not Found\r\n\r\n")

                # handle POST /files
                elif method == "POST" and path.startswith("/files/"):
                    content_length = int(headers.get("content-length", 0))
                    body_start = data.find(b"\r\n\r\n") + 4
                    body = data[body_start:body_start + content_length]

                    fname = path[len("/files/"):]
                    fpath = os.path.join(files_dir, fname)
                    with open(fpath, "wb") as f:
                        f.write(body)

                    client_socket.sendall(b"HTTP/1.1 201 Created\r\n\r\n")

                else:
                    client_socket.sendall(b"HTTP/1.1 404 Not Found\r\n\r\n")

                if close_after_response:
                    break

            except Exception as e:
                print("Error:", e)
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
