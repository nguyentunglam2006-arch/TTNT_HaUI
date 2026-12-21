import ast
import json
import time
import tempfile
import traceback
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HOST = "127.0.0.1"
PORT = 8000
ROOT = Path(__file__).resolve().parent
MAX_REQUEST_SIZE = 15 * 1024 * 1024
ALGORITHM_PATH = ROOT / "exam_scheduling_dsatur.py"


class DSATURTraceInjector(ast.NodeTransformer):
    """Chèn ghi nhận bước bên trong dsatur mà không đổi quy tắc thuật toán."""
    def __init__(self):
        self.injected = False
        self.in_dsatur = False

    def visit_FunctionDef(self, node):
        if node.name != "dsatur":
            return self.generic_visit(node)

        previous = self.in_dsatur
        self.in_dsatur = True
        node = self.generic_visit(node)
        self.in_dsatur = previous

        node.body.insert(0, ast.Global(names=["__dsatur_trace__"]))
        node.body.insert(1, ast.parse("__dsatur_trace__ = []").body[0])
        return node

    def visit_Assign(self, node):
        node = self.generic_visit(node)
        if self.in_dsatur:
            for target in node.targets:
                if (isinstance(target, ast.Subscript)
                    and isinstance(target.value, ast.Name)
                    and target.value.id == "schedule"
                    and isinstance(target.slice, ast.Name)
                    and target.slice.id == "selected"):
                    capture = ast.parse(
                        "__dsatur_trace__.append({"
                        "'course_id': selected, "
                        "'saturation': max_sat, "
                        "'degree': max_deg, "
                        "'forbidden_slots': sorted(neighbor_colors[selected]), "
                        "'slot': slot"
                        "})"
                    ).body[0]
                    self.injected = True
                    return [capture, node]
        return node


class DSATURServer(BaseHTTPRequestHandler):
    def send_json(self, status, data):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path not in ("/", "/index.html"):
            self.send_json(404, {"error": "Không tìm thấy trang."})
            return
        html_path = ROOT / "index.html"
        if not html_path.exists():
            self.send_json(404, {"error": "Không tìm thấy index.html cùng thư mục với server.py."})
            return
        body = html_path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path != "/api/run":
            self.send_json(404, {"error": "Đường dẫn API không tồn tại."})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > MAX_REQUEST_SIZE:
                raise ValueError("Dung lượng dữ liệu không hợp lệ hoặc vượt quá 15 MB.")

            request_data = json.loads(self.rfile.read(length).decode("utf-8"))
            json_data = request_data.get("data") if isinstance(request_data, dict) else None

            if not isinstance(json_data, dict):
                raise ValueError("Dữ liệu JSON không hợp lệ.")
            if not isinstance(json_data.get("courses"), list):
                raise ValueError("JSON cần có danh sách 'courses'.")
            if not isinstance(json_data.get("students"), list):
                raise ValueError("JSON cần có danh sách 'students'.")

            # Đọc file thuật toán cạnh server.py; AST chỉ chèn ghi nhận trace.
            if not ALGORITHM_PATH.is_file():
                raise ValueError(
                    f"Không tìm thấy {ALGORITHM_PATH.name} cùng thư mục với server.py."
                )
            python_source = ALGORITHM_PATH.read_text(encoding="utf-8-sig")
            tree = ast.parse(python_source, filename=str(ALGORITHM_PATH))
            injector = DSATURTraceInjector()
            tree = injector.visit(tree)
            if not injector.injected:
                raise ValueError(
                    "Không thể ghi nhận từng bước: file .py không có lệnh "
                    "'schedule[selected] = slot' trong hàm dsatur."
                )
            ast.fix_missing_locations(tree)

            namespace = {
                "__name__": "exam_algorithm",
                "__file__": str(ALGORITHM_PATH),
                "__dsatur_trace__": []
            }
            exec(compile(tree, str(ALGORITHM_PATH), "exec"), namespace)

            required = ["load_data", "build_conflict_graph", "dsatur", "validate_schedule"]
            missing = [name for name in required if not callable(namespace.get(name))]
            if missing:
                raise ValueError("File Python thiếu hàm: " + ", ".join(missing))

            temp_path = None
            try:
                with tempfile.NamedTemporaryFile(
                    mode="w", encoding="utf-8", suffix=".json", delete=False
                ) as temp_file:
                    json.dump(json_data, temp_file, ensure_ascii=False)
                    temp_path = temp_file.name
                courses, registrations = namespace["load_data"](temp_path)
            finally:
                if temp_path:
                    Path(temp_path).unlink(missing_ok=True)

            if not courses:
                raise ValueError("Không có môn học hợp lệ trong file JSON.")

            adjacency, _ = namespace["build_conflict_graph"](courses, registrations)
            start_time = time.perf_counter()
            schedule = namespace["dsatur"](courses, adjacency)
            elapsed_ms = (time.perf_counter() - start_time) * 1000

            is_valid, errors = namespace["validate_schedule"](
                courses, adjacency, registrations, schedule
            )

            slots_by_number = {}
            for course_id, slot in schedule.items():
                slots_by_number.setdefault(int(slot), []).append(str(course_id))
            slots = [
                {
                    "slot": number,
                    "courses": [
                        {"id": cid, "name": str(courses[cid])}
                        for cid in sorted(slots_by_number[number])
                    ]
                }
                for number in sorted(slots_by_number)
            ]

            students = []
            for student_id, enrolled in registrations.items():
                exams = [
                    {"id": str(cid), "name": str(courses[cid]), "slot": int(schedule[cid])}
                    for cid in enrolled if cid in schedule
                ]
                exams.sort(key=lambda item: (item["slot"], item["id"]))
                students.append({"student_id": str(student_id), "exams": exams})
            students.sort(key=lambda item: item["student_id"])

            edges = []
            for u, neighbors in adjacency.items():
                for v in neighbors:
                    if str(u) < str(v):
                        edges.append([str(u), str(v)])

            trace = [
                {
                    "course_id": str(item["course_id"]),
                    "course_name": str(courses[item["course_id"]]),
                    "saturation": int(item["saturation"]),
                    "degree": int(item["degree"]),
                    "forbidden_slots": [int(x) for x in item["forbidden_slots"]],
                    "slot": int(item["slot"])
                }
                for item in namespace["__dsatur_trace__"]
            ]

            self.send_json(200, {
                "ok": True,
                "valid": bool(is_valid),
                "errors": [str(error) for error in errors[:200]],
                "stats": {
                    "course_count": len(courses),
                    "student_count": len(registrations),
                    "edge_count": len(edges),
                    "slot_count": len(slots),
                    "elapsed_ms": round(elapsed_ms, 3)
                },
                "courses": [{"id": str(cid), "name": str(name)} for cid, name in courses.items()],
                "edges": edges,
                "trace": trace,
                "slots": slots,
                "students": students
            })
        except Exception as error:
            self.send_json(400, {
                "ok": False,
                "error": str(error),
                "detail": traceback.format_exc(limit=3)
            })

    def log_message(self, format_string, *args):
        print("[SERVER] " + format_string % args)


if __name__ == "__main__":
    print("=" * 58)
    print("MAY CHU XEP LICH THI DSATUR DANG CHAY")
    print(f"Mo trinh duyet tai: http://{HOST}:{PORT}")
    print("Nhan Ctrl + C trong cua so nay de dung may chu.")
    print("=" * 58)
    server = ThreadingHTTPServer((HOST, PORT), DSATURServer)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nDa dung may chu.")
        server.server_close()
