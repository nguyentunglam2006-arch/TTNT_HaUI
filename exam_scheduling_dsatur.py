import json                                    # bước 1: nạp thư viện đọc/ghi JSON
import time                                     # bước 2: nạp thư viện đo thời gian chạy
from collections import defaultdict             # bước 3: nạp defaultdict (dict tự tạo giá trị mặc định)


def load_data(file_path):
    """Đọc danh sách môn thi và đăng ký của sinh viên từ file JSON."""
    with open(file_path, "r", encoding="utf-8") as f:   # bước 1: mở file JSON ở chế độ đọc, encoding utf-8
        raw_data = json.load(f)                          # bước 2: parse nội dung file thành dict Python

    courses = {}                                          # bước 3: khởi tạo dict rỗng để chứa {mã môn: tên môn}
    for item in raw_data.get("courses", []):              # bước 4: duyệt từng phần tử trong mảng "courses" (rỗng nếu thiếu key)
        course_id = str(item["id"]).strip()               # bước 5: lấy id môn, ép chuỗi, xóa khoảng trắng thừa
        course_name = str(item["name"]).strip()           # bước 6: lấy tên môn, ép chuỗi, xóa khoảng trắng thừa
        courses[course_id] = course_name                  # bước 7: lưu vào dict courses

    registrations = defaultdict(list)                      # bước 8: khởi tạo dict {mã SV: list môn}, mặc định list rỗng
    for student in raw_data.get("students", []):           # bước 9: duyệt từng sinh viên trong mảng "students"
        student_id = str(student["student_id"]).strip()    # bước 10: lấy mã SV, ép chuỗi, xóa khoảng trắng
        enrolled = [
            str(cid).strip()                                # bước 11: ép chuỗi + strip từng mã môn SV đăng ký
            for cid in student.get("enrolled_courses", [])  # bước 12: duyệt mảng "enrolled_courses" (rỗng nếu thiếu)
            if str(cid).strip() in courses                  # bước 13: chỉ giữ mã môn tồn tại trong courses
        ]
        # Loại bỏ mã môn trùng lặp trong cùng 1 sinh viên
        registrations[student_id] = list(dict.fromkeys(enrolled))  # bước 14: khử trùng lặp nhưng giữ thứ tự xuất hiện

    return courses, dict(registrations)                     # bước 15: trả về courses và registrations (convert về dict thường)


def build_conflict_graph(courses, registrations):
    """Xây dựng đồ thị xung đột từ danh sách môn thi và đăng ký sinh viên."""
    adj = {cid: set() for cid in courses}          # bước 1: khởi tạo adjacency list, mỗi môn -> set rỗng các môn kề
    edge_count = 0                                  # bước 2: biến đếm số cạnh đã thêm

    for student_id, enrolled in registrations.items():   # bước 3: duyệt từng SV và danh sách môn họ đăng ký
        n = len(enrolled)                                 # bước 4: số môn SV này đăng ký
        for i in range(n):                                # bước 5: duyệt chỉ số môn thứ i
            for j in range(i + 1, n):                     # bước 6: duyệt chỉ số môn thứ j (j > i, tránh lặp cặp)
                u, v = enrolled[i], enrolled[j]             # bước 7: lấy cặp mã môn (u, v)
                if v not in adj[u]:                         # bước 8: nếu cạnh (u,v) chưa tồn tại
                    adj[u].add(v)                            # bước 9: thêm v vào tập kề của u
                    adj[v].add(u)                            # bước 10: thêm u vào tập kề của v (đồ thị vô hướng)
                    edge_count += 1                          # bước 11: tăng biến đếm cạnh

    return adj, edge_count                          # bước 12: trả về đồ thị kề và tổng số cạnh


def dsatur(courses, adj):
    """Thuật toán tô màu đồ thị kết hợp heuristic DSATUR (ca thi bắt đầu từ 1)."""
    schedule = {}                                            # bước 1: dict kết quả {mã môn: ca thi}
    course_ids = sorted(courses.keys())                      # bước 2: danh sách mã môn đã sắp xếp (duyệt ổn định)
    degrees = {cid: len(adj[cid]) for cid in course_ids}     # bước 3: tính bậc (số môn xung đột) của từng môn

    # Lưu các ca thi đã được sử dụng bởi những môn kề với từng môn học
    neighbor_colors = {cid: set() for cid in course_ids}      # bước 4: set ca thi mà các môn kề mỗi môn đã dùng

    while len(schedule) < len(course_ids):                    # bước 5: lặp đến khi mọi môn đều có ca thi
        selected = None                                        # bước 6: biến lưu môn được chọn ở vòng này
        max_sat = -1                                           # bước 7: độ bão hòa lớn nhất tìm được (khởi tạo nhỏ)
        max_deg = -1                                           # bước 8: bậc lớn nhất tương ứng (dùng để phá hòa)

        # Tìm đỉnh chưa xếp ca có độ bão hòa lớn nhất (nếu hòa, chọn bậc lớn nhất)
        for cid in course_ids:                                 # bước 9: duyệt toàn bộ môn học
            if cid in schedule:                                 # bước 10: bỏ qua môn đã có ca thi
                continue

            sat = len(neighbor_colors[cid])                     # bước 11: độ bão hòa = số màu khác nhau ở các môn kề
            deg = degrees[cid]                                  # bước 12: bậc của môn này

            if (sat > max_sat) or (sat == max_sat and deg > max_deg):  # bước 13: so sánh ưu tiên sat rồi đến deg
                selected = cid                                   # bước 14: cập nhật môn được chọn
                max_sat = sat                                    # bước 15: cập nhật độ bão hòa lớn nhất
                max_deg = deg                                    # bước 16: cập nhật bậc lớn nhất

        # Tìm ca thi nhỏ nhất chưa bị các môn kề sử dụng
        slot = 1                                                 # bước 17: thử ca thi từ 1
        while slot in neighbor_colors[selected]:                 # bước 18: nếu ca này đã bị môn kề dùng
            slot += 1                                             # bước 19: tăng lên ca tiếp theo

        schedule[selected] = slot                                 # bước 20: gán ca thi cho môn được chọn

        # Cập nhật các ca thi đã sử dụng của những môn kề
        for nb in adj[selected]:                                  # bước 21: duyệt từng môn kề với môn vừa gán
            neighbor_colors[nb].add(slot)                          # bước 22: thêm ca thi mới vào set của môn kề đó

    return schedule                                               # bước 23: trả về lịch thi hoàn chỉnh


def validate_schedule(courses, adj, registrations, schedule):
    """Kiểm tra 3 nhóm ràng buộc hợp lệ của kết quả xếp lịch thi."""
    errors = []                                                    # bước 1: list chứa thông báo lỗi

    # 1. Kiểm tra mọi môn học đều đã được xếp ca thi nguyên dương
    for cid in courses:                                            # bước 2: duyệt từng môn học
        if cid not in schedule or not isinstance(schedule[cid], int) or schedule[cid] <= 0:  # bước 3: kiểm tra có ca & hợp lệ
            errors.append(f"Môn {cid} chưa được gán ca thi hợp lệ.")  # bước 4: ghi lỗi nếu không hợp lệ
    if errors:                                                       # bước 5: nếu đã có lỗi ở bước trên
        return False, errors                                        # bước 6: dừng sớm, trả lỗi ngay (không kiểm tiếp)

    # 2. Kiểm tra trên từng cạnh của đồ thị xung đột G = (V, E)
    for u, neighbors in adj.items():                                 # bước 7: duyệt từng đỉnh u và tập kề của nó
        for v in neighbors:                                          # bước 8: duyệt từng đỉnh kề v
            if u < v and schedule[u] == schedule[v]:                  # bước 9: chỉ xét 1 chiều (u<v) tránh trùng lặp, kiểm tra cùng ca
                errors.append(f"Xung đột cạnh: {u} và {v} cùng ở Ca {schedule[u]}.")  # bước 10: ghi lỗi xung đột cạnh

    # 3. Kiểm tra trực tiếp trên danh sách đăng ký của từng sinh viên
    for student_id, enrolled in registrations.items():              # bước 11: duyệt từng SV
        slot_map = {}                                                 # bước 12: dict {ca thi: mã môn} đã gặp của SV này
        for cid in enrolled:                                          # bước 13: duyệt từng môn SV đăng ký
            slot = schedule[cid]                                       # bước 14: lấy ca thi của môn đó
            if slot in slot_map:                                       # bước 15: nếu ca này đã có môn khác chiếm
                errors.append(f"Trùng lịch SV {student_id}: {slot_map[slot]} và {cid} (Ca {slot}).")  # bước 16: ghi lỗi trùng lịch SV
            else:
                slot_map[slot] = cid                                    # bước 17: đánh dấu ca này đã dùng bởi môn cid

    return len(errors) == 0, errors                                   # bước 18: hợp lệ nếu không còn lỗi nào, trả kèm list lỗi


def print_schedule(courses, adj, registrations, schedule, algorithm_name="DSATUR"):
    """Tổng hợp và in bảng phân bổ lịch thi theo từng ca thi."""
    slots = defaultdict(list)                                         # bước 1: dict {ca thi: list mã môn} để gom nhóm
    for cid, slot in schedule.items():                                 # bước 2: duyệt từng cặp (môn, ca thi) trong schedule
        slots[slot].append(cid)                                        # bước 3: thêm mã môn vào nhóm ca thi tương ứng

    total_edges = sum(len(neighbors) for neighbors in adj.values()) // 2  # bước 4: tổng bậc chia 2 = số cạnh (mỗi cạnh đếm 2 lần)
    print("=" * 70)                                                    # bước 5: in dòng kẻ ngăn cách
    print(f"KẾT QUẢ XẾP LỊCH THI - THUẬT TOÁN: {algorithm_name} ({len(slots)} CA THI)")  # bước 6: in tiêu đề + số ca thi dùng
    print(f"Số môn: {len(courses)} | Số SV: {len(registrations)} | Số cạnh xung đột: {total_edges}")  # bước 7: in thống kê tổng quan
    print("-" * 70)                                                    # bước 8: in dòng kẻ phụ
    for slot in sorted(slots.keys()):                                  # bước 9: duyệt các ca thi theo thứ tự tăng dần
        cids = sorted(slots[slot])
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
