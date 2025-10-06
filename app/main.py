import socket  # noqa: F401


def main():
    server_socket = socket.create_server(("localhost", 4221), reuse_port=True)

    while True:
        client_socket, client_address = server_socket.accept()
        request = client_socket.recv(1024).decode("utf-8")

        
        lines = request.split("\r\n")
        if len(lines) < 1:
            client_socket.close()
            continue

        
        first_line = lines[0]
        parts = first_line.split(" ")
        if len(parts) < 2:
            client_socket.close()
            continue

        method, path = parts[0], parts[1]

        # /echo/{str}
        if path.startswith("/echo/"):
            message = path[len("/echo/"):]
            body = message
            headers = (
                "HTTP/1.1 200 OK\r\n"
                "Content-Type: text/plain\r\n"
                f"Content-Length: {len(body)}\r\n"
                "\r\n"
            )
            response = headers + body

        # /user-agent
        elif path == "/user-agent":
            # find header "User-Agent:"
            user_agent = ""
            for line in lines:
                if line.lower().startswith("user-agent:"):
                    # get value after "User-Agent:"
                    user_agent = line.split(":", 1)[1].strip()
                    break

            body = user_agent
            headers = (
                "HTTP/1.1 200 OK\r\n"
                "Content-Type: text/plain\r\n"
                f"Content-Length: {len(body)}\r\n"
                "\r\n"
            )
            response = headers + body

        # root path
        elif path == "/":
            response = "HTTP/1.1 200 OK\r\n\r\n"

        # other path 
        else:
            response = "HTTP/1.1 404 Not Found\r\n\r\n"

        client_socket.sendall(response.encode("utf-8"))
        client_socket.close()


if __name__ == "__main__":
    main()
