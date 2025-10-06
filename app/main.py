import socket
import sys
import os

def handle_client(client_socket, files_dir):
    data = client_socket.recv(1024)
    if not data:
        client_socket.close()
        return

    lines = data.decode().split("\r\n")
    method, path, *_ = lines[0].split()

    if method == "GET":
        if path == "/":
            response = "HTTP/1.1 200 OK\r\n\r\n"

        elif path.startswith("/echo/"):
            msg = path[len("/echo/"):]
            response = f"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nContent-Length: {len(msg)}\r\n\r\n{msg}"

        elif path == "/user-agent":
            agent = ""
            for h in lines[1:]:
                if h.lower().startswith("user-agent:"):
                    agent = h.split(":", 1)[1].strip()
                    break
            response = f"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nContent-Length: {len(agent)}\r\n\r\n{agent}"

        elif path.startswith("/files/"):
            fname = path[len("/files/"):]
            fpath = os.path.join(files_dir, fname)
            if os.path.isfile(fpath):
                with open(fpath, "rb") as f:
                    content = f.read()
                headers = f"HTTP/1.1 200 OK\r\nContent-Type: application/octet-stream\r\nContent-Length: {len(content)}\r\n\r\n"
                client_socket.sendall(headers.encode() + content)
                client_socket.close()
                return
            else:
                response = "HTTP/1.1 404 Not Found\r\n\r\n"
        else:
            response = "HTTP/1.1 404 Not Found\r\n\r\n"

        client_socket.sendall(response.encode())
    client_socket.close()

def main():
    if len(sys.argv)!=3 or sys.argv[1]!="--directory":
        print("Usage: python3 main.py --directory /path/to/files")
        sys.exit(1)
    files_dir = sys.argv[2]
    if not os.path.isdir(files_dir):
        print("Directory does not exist")
        sys.exit(1)

    server = socket.create_server(("localhost", 4221))
    print("Server running on localhost:4221")

    while True:
        client, _ = server.accept()
        handle_client(client, files_dir)

if __name__=="__main__":
    main()
