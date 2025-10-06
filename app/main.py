import socket, threading, sys, os

def handle_client(client_socket, files_dir):
    with client_socket:
        data = client_socket.recv(1024)
        if not data: return

        lines = data.decode().split("\r\n")
        method, path, *_ = lines[0].split()

        # GET requests
        if method == "GET":
            if path == "/":
                client_socket.sendall(b"HTTP/1.1 200 OK\r\n\r\n")

            elif path.startswith("/echo/"):
                msg = path[len("/echo/"):]
                resp = f"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nContent-Length: {len(msg)}\r\n\r\n{msg}"
                client_socket.sendall(resp.encode())

            elif path == "/user-agent":
                agent = ""
                for h in lines[1:]:
                    if h.lower().startswith("user-agent:"):
                        agent = h.split(":",1)[1].strip()
                        break
                resp = f"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nContent-Length: {len(agent)}\r\n\r\n{agent}"
                client_socket.sendall(resp.encode())

            elif path.startswith("/files/"):
                fname = path[len("/files/"):]
                fpath = os.path.join(files_dir, fname)
                if os.path.isfile(fpath):
                    with open(fpath, "rb") as f:
                        content = f.read()
                    headers = f"HTTP/1.1 200 OK\r\nContent-Type: application/octet-stream\r\nContent-Length: {len(content)}\r\n\r\n"
                    client_socket.sendall(headers.encode()+content)
                else:
                    client_socket.sendall(b"HTTP/1.1 404 Not Found\r\n\r\n")
            else:
                client_socket.sendall(b"HTTP/1.1 404 Not Found\r\n\r\n")

        # POST requests
        elif method == "POST" and path.startswith("/files/"):
            fname = path[len("/files/"):]
            content_length = 0
            for h in lines[1:]:
                if h.lower().startswith("content-length:"):
                    content_length = int(h.split(":",1)[1].strip())
                    break
            # body may be after empty line
            body_index = data.find(b"\r\n\r\n") + 4
            body = data[body_index:body_index+content_length]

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

    server = socket.create_server(("localhost",4221))
    print("Server running on localhost:4221")

    while True:
        client, _ = server.accept()
        threading.Thread(target=handle_client, args=(client, files_dir)).start()

if __name__=="__main__":
    main()
