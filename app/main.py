import socket  # noqa: F401


def main():
    # สร้าง server socket
    server_socket = socket.create_server(("localhost", 4221), reuse_port=True)

    while True:  # ให้รับหลาย request ได้ (ไม่ต้องปิดหลังอันเดียว)
        client_socket, client_address = server_socket.accept()  # รอ client
        request = client_socket.recv(1024).decode("utf-8")

        # แยกบรรทัดแรก เช่น "GET /echo/abc HTTP/1.1"
        first_line = request.split("\r\n")[0]
        parts = first_line.split(" ")
        if len(parts) < 2:
            client_socket.close()
            continue

        method, path = parts[0], parts[1]

        # ✅ กรณี /echo/{str}
        if path.startswith("/echo/"):
            message = path[len("/echo/"):]  # ตัดข้อความหลัง /echo/
            body = message
            headers = (
                "HTTP/1.1 200 OK\r\n"
                "Content-Type: text/plain\r\n"
                f"Content-Length: {len(body)}\r\n"
                "\r\n"
            )
            response = headers + body

        # ✅ กรณี root /
        elif path == "/":
            response = "HTTP/1.1 200 OK\r\n\r\n"

        # ❌ อื่น ๆ = 404
        else:
            response = "HTTP/1.1 404 Not Found\r\n\r\n"

        # ส่งกลับไป
        client_socket.sendall(response.encode("utf-8"))
        client_socket.close()


if __name__ == "__main__":
    main()
