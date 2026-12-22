import json
import time
from collections import defaultdict

"""
Các bước thực hiện:
    Bước 1: Đọc dữ liệu từ file JSON.
    Bước 2: Lấy danh sách mã môn và tên môn thi.
    Bước 3: Lấy danh sách môn thi sinh viên đăng ký.
    Bước 4: Loại bỏ mã môn không hợp lệ và bị trùng.
    Bước 5: Trả về danh sách môn thi và đăng ký.
"""
def load_data(file_path):
    """Đọc danh sách môn thi và đăng ký của sinh viên từ file JSON."""
    with open(file_path, "r", encoding="utf-8") as f:
        raw_data = json.load(f)

    courses = {}
    for item in raw_data.get("courses", []):
        course_id = str(item["id"]).strip()
        course_name = str(item["name"]).strip()
        courses[course_id] = course_name

    registrations = defaultdict(list)
    for student in raw_data.get("students", []):
        student_id = str(student["student_id"]).strip()
        enrolled = [
            str(cid).strip()
            for cid in student.get("enrolled_courses", [])
            if str(cid).strip() in courses
        ]
        # Loại bỏ mã môn trùng lặp trong cùng 1 sinh viên
        registrations[student_id] = list(dict.fromkeys(enrolled))

    return courses, dict(registrations)

"""
Các bước thực hiện:
    Bước 1: Khởi tạo các đỉnh tương ứng với môn thi.
    Bước 2: Duyệt danh sách môn thi của từng sinh viên.
    Bước 3: Tạo cạnh giữa hai môn có sinh viên đăng ký chung.
    Bước 4: Trả về đồ thị xung đột và số cạnh.
"""
def build_conflict_graph(courses, registrations):
    """Xây dựng đồ thị xung đột từ danh sách môn thi và đăng ký sinh viên."""
    adj = {cid: set() for cid in courses}
    edge_count = 0

    for student_id, enrolled in registrations.items():
        n = len(enrolled)
        for i in range(n):
            for j in range(i + 1, n):
                u, v = enrolled[i], enrolled[j]
                if v not in adj[u]:
                    adj[u].add(v)
                    adj[v].add(u)
                    edge_count += 1

    return adj, edge_count

"""
Các bước thực hiện:
    Bước 1: Khởi tạo bậc và độ bão hòa của các đỉnh.
    Bước 2: Chọn đỉnh chưa tô màu có độ bão hòa lớn nhất.
    Bước 3: Nếu bằng nhau, ưu tiên đỉnh có bậc lớn hơn.
    Bước 4: Gán màu nhỏ nhất chưa được sử dụng ở các đỉnh kề.
    Bước 5: Cập nhật độ bão hòa của các đỉnh liên quan.
    Bước 6: Lặp lại đến khi tất cả đỉnh được tô màu.
    Bước 7: Trả về lịch thi.
"""
def dsatur(courses, adj):
    """Thuật toán tô màu đồ thị kết hợp heuristic DSATUR (ca thi bắt đầu từ 1)."""
    schedule = {}
    course_ids = sorted(courses.keys())
    degrees = {cid: len(adj[cid]) for cid in course_ids}

    # Lưu các ca thi đã được sử dụng bởi những môn kề với từng môn học
    neighbor_colors = {cid: set() for cid in course_ids}

    while len(schedule) < len(course_ids):
        selected = None
        max_sat = -1
        max_deg = -1

        # Tìm đỉnh chưa xếp ca có độ bão hòa lớn nhất (nếu hòa, chọn bậc lớn nhất)
        for cid in course_ids:
            if cid in schedule:
                continue

            sat = len(neighbor_colors[cid])
            deg = degrees[cid]

            if (sat > max_sat) or (sat == max_sat and deg > max_deg):
                selected = cid
                max_sat = sat
                max_deg = deg

        # Tìm ca thi nhỏ nhất chưa bị các môn kề sử dụng
        slot = 1
        while slot in neighbor_colors[selected]:
            slot += 1

        schedule[selected] = slot

        # Cập nhật các ca thi đã sử dụng của những môn kề
        for nb in adj[selected]:
            neighbor_colors[nb].add(slot)

    return schedule

"""
Các bước thực hiện:
    Bước 1: Kiểm tra tất cả môn thi đã được gán ca hợp lệ.
    Bước 2: Kiểm tra các môn có xung đột không trùng ca.
    Bước 3: Kiểm tra trực tiếp lịch thi của từng sinh viên.
    Bước 4: Trả về kết quả hợp lệ và danh sách lỗi.
"""
def validate_schedule(courses, adj, registrations, schedule):
    """Kiểm tra 3 nhóm ràng buộc hợp lệ của kết quả xếp lịch thi."""
    errors = []

    # 1. Kiểm tra mọi môn học đều đã được xếp ca thi nguyên dương
    for cid in courses:
        if cid not in schedule or not isinstance(schedule[cid], int) or schedule[cid] <= 0:
            errors.append(f"Môn {cid} chưa được gán ca thi hợp lệ.")
    if errors:
        return False, errors

    # 2. Kiểm tra trên từng cạnh của đồ thị xung đột G = (V, E)
    for u, neighbors in adj.items():
        for v in neighbors:
            if u < v and schedule[u] == schedule[v]:
                errors.append(f"Xung đột cạnh: {u} và {v} cùng ở Ca {schedule[u]}.")

    # 3. Kiểm tra trực tiếp trên danh sách đăng ký của từng sinh viên
    for student_id, enrolled in registrations.items():
        slot_map = {}
        for cid in enrolled:
            slot = schedule[cid]
            if slot in slot_map:
                errors.append(f"Trùng lịch SV {student_id}: {slot_map[slot]} và {cid} (Ca {slot}).")
            else:
                slot_map[slot] = cid

    return len(errors) == 0, errors

"""
Các bước thực hiện:
    Bước 1: Nhóm các môn thi theo từng ca.
    Bước 2: Thống kê số ca, số môn, số sinh viên và số cạnh.
    Bước 3: Sắp xếp và hiển thị danh sách môn theo từng ca.
    Bước 4: In kết quả lịch thi ra màn hình.
"""
def print_schedule(courses, adj, registrations, schedule, algorithm_name="DSATUR"):
    """Tổng hợp và in bảng phân bổ lịch thi theo từng ca thi."""
    slots = defaultdict(list)
    for cid, slot in schedule.items():
        slots[slot].append(cid)

    total_edges = sum(len(neighbors) for neighbors in adj.values()) // 2
    print("=" * 70)
    print(f"KẾT QUẢ XẾP LỊCH THI - THUẬT TOÁN: {algorithm_name} ({len(slots)} CA THI)")
    print(f"Số môn: {len(courses)} | Số SV: {len(registrations)} | Số cạnh xung đột: {total_edges}")
    print("-" * 70)
    for slot in sorted(slots.keys()):
        cids = sorted(slots[slot])
        print(f"\nCa {slot} ({len(cids)} môn):")
        for cid in cids:
            print(f"  - {cid}: {courses[cid]}")
    print("\n" + "=" * 70)

"""
Các bước thực hiện:
    Bước 1: Đọc dữ liệu đầu vào.
    Bước 2: Xây dựng đồ thị xung đột.
    Bước 3: Chạy thuật toán DSATUR và đo thời gian.
    Bước 4: Kiểm tra tính hợp lệ của lịch thi.
    Bước 5: In lịch thi và thông báo kết quả.
"""
def main(data_file="exam_data.json"):
    """Hàm điều phối chính (main pipeline) của hệ thống xếp lịch thi."""
    courses, registrations = load_data(data_file)
    adj, _ = build_conflict_graph(courses, registrations)

    start_time = time.perf_counter()
    schedule = dsatur(courses, adj)
    elapsed_ms = (time.perf_counter() - start_time) * 1000.0

    is_valid, errors = validate_schedule(courses, adj, registrations, schedule)
    print_schedule(courses, adj, registrations, schedule, algorithm_name="DSATUR")
    if is_valid:
        print(f"[HỢP LỆ] Thỏa mãn 100% ràng buộc không trùng ca ({elapsed_ms:.3f} ms).")
    else:
        print("[LỖI] Lịch thi không hợp lệ:")
        for err in errors:
            print(" -", err)


if __name__ == "__main__":
    main()
