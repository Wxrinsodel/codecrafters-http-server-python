import socket  # noqa: F401
import threading


def handle_client(client_socket):
    with client_socket:
        data = client_socket.recv(1024)
        if not data:
            return

        packet_split = data.decode().split("\r\n")
        request_line = packet_split[0]
        method, path, _ = request_line.split()

        # root path
        if method == "GET" and path == "/":
            response = "HTTP/1.1 200 OK\r\n\r\n"

        # /echo/{str}
        elif method == "GET" and path.startswith("/echo/"):
            message = path[len("/echo/"):]
            response = f"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nContent-Length: {len(message)}\r\n\r\n{message}"

        # /user-agent
        elif method == "GET" and path == "/user-agent":
            # find User-Agent from header
            agent_val = ""
            for header in packet_split[1:]:
                if header.lower().startswith("user-agent:"):
                    agent_val = header.split(":", 1)[1].strip()
                    break
            response = f"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nContent-Length: {len(agent_val)}\r\n\r\n{agent_val}"
        else:
            response = "HTTP/1.1 404 Not Found\r\n\r\n"

        client_socket.sendall(response.encode())


def main():
    server_socket = socket.create_server(("localhost", 4221)) # start server once on localhost

    while True:
        client_socket, _ = server_socket.accept()
        threading.Thread(target=handle_client, args=(client_socket,)).start()


if __name__ == "__main__":
    main()
