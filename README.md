# Xếp lịch thi không trùng ca bằng DSATUR

## 1. Giới thiệu

Chương trình phân ca thi sao cho không sinh viên nào phải thi hai môn trong cùng một ca, dựa trên mô hình tô màu đồ thị và thuật toán DSATUR:

- Mỗi môn học là một **đỉnh**.
- Hai môn có ít nhất một sinh viên đăng ký chung được nối bằng một **cạnh xung đột**.
- Mỗi màu là một **ca thi**. Hai đỉnh kề nhau không được cùng màu.

Trên giao diện web, bạn chỉ cần chọn dữ liệu JSON. Máy chủ tự dùng file `exam_scheduling_dsatur.py` đặt cùng thư mục.

## 2. Cài đặt

1. Cài Python 3.9 trở lên. Trên Windows, chọn **Add Python to PATH** khi cài.
2. Mở CMD và kiểm tra bằng lệnh `python --version`.
3. Dùng trình duyệt Chrome, Edge hoặc Firefox.

Chương trình chỉ dùng thư viện chuẩn của Python, không cần cài thêm thư viện, XAMPP, PHP hay MySQL.

## 3. Cấu trúc thư mục

```text
ThuMucChuongTrinh/
├── server.py                    Máy chủ web và API
├── index.html                   Giao diện
├── exam_scheduling_dsatur.py    Thuật toán DSATUR
├── exam_data.json               Dữ liệu (cần khi chạy bằng dòng lệnh)
└── README.md
```

`server.py`, `index.html` và `exam_scheduling_dsatur.py` phải nằm cùng một thư mục. Tên file thuật toán phải đúng như trên, không có hậu tố như `(5)`. File JSON chọn trên giao diện có thể đặt ở bất kỳ đâu và mang tên bất kỳ.

## 4. Cách chạy

### Giao diện web

1. Mở thư mục chương trình, nhập `cmd` vào thanh địa chỉ của File Explorer rồi nhấn Enter.
2. Chạy `python server.py`.
3. Giữ cửa sổ CMD mở và truy cập `http://127.0.0.1:8000`. Không mở trực tiếp `index.html`.
4. Chọn file `.json`, hoặc nhấn **Nạp dữ liệu mẫu**. Có thể sửa nội dung ngay trong ô văn bản.
5. Nhấn **Chạy thuật toán Python**.

Nhấn `Ctrl + C` trong CMD để dừng máy chủ.

### Dòng lệnh

Đặt `exam_data.json` trong thư mục chương trình, mở CMD tại đó rồi chạy:

```bash
python exam_scheduling_dsatur.py
```

Kết quả được in ra CMD. Cách này đọc `exam_data.json`; muốn dùng file khác, hãy sửa lời gọi `main()` ở cuối file, ví dụ `main("du_lieu_khac.json")`.

## 5. Định dạng JSON

```json
{
  "courses": [
    {"id": "IT6094", "name": "Trí tuệ nhân tạo"},
    {"id": "IT6126", "name": "Hệ thống cơ sở dữ liệu"}
  ],
  "students": [
    {"student_id": "SV0001", "enrolled_courses": ["IT6094", "IT6126"]},
    {"student_id": "SV0002", "enrolled_courses": ["IT6094"]}
  ]
}
```

| Trường | Ý nghĩa |
|---|---|
| `courses` | Danh sách môn cần xếp lịch, phải có ít nhất một môn |
| `id`, `name` | Mã môn và tên môn |
| `students` | Danh sách sinh viên |
| `student_id` | Mã sinh viên |
| `enrolled_courses` | Danh sách mã môn sinh viên đăng ký |

Quy tắc xử lý dữ liệu:

- Khoảng trắng ở đầu và cuối mã, tên được loại bỏ.
- Mã môn không có trong `courses` bị bỏ qua mà không báo lỗi.
- Môn đăng ký lặp của một sinh viên chỉ được tính một lần.
- Mã môn và mã sinh viên phải duy nhất. Nếu trùng, bản ghi sau ghi đè bản ghi trước.
- Sinh viên thiếu `enrolled_courses` được xem là không đăng ký môn nào.
- Dữ liệu gửi lên máy chủ không được vượt quá 15 MB.

## 6. Quy trình xử lý

1. Trình duyệt gửi dữ liệu JSON đến `POST /api/run`, theo dạng `{"data": {...}}`.
2. `server.py` đọc `exam_scheduling_dsatur.py` và chèn thêm lệnh ghi lại từng bước khi chạy. File trên đĩa không bị thay đổi.
3. `load_data` đọc dữ liệu qua một file tạm, file này được xóa sau khi đọc.
4. `build_conflict_graph` dựng đồ thị xung đột.
5. `dsatur` xếp ca. Mỗi lượt:
   - chọn môn chưa xếp có **độ bão hòa** lớn nhất (số ca khác nhau mà các môn kề đã dùng);
   - nếu bằng nhau, chọn môn có **bậc** lớn hơn; nếu vẫn bằng, chọn mã môn đứng trước theo thứ tự chuỗi;
   - gán ca có số nhỏ nhất chưa bị môn kề sử dụng.
6. `validate_schedule` kiểm tra mọi môn đã có ca, hai môn kề không cùng ca và không sinh viên nào bị trùng ca.
7. Giao diện hiển thị thống kê, danh sách ca thi, đồ thị xung đột, bảng từng bước DSATUR và lịch của từng sinh viên.

Máy chủ đọc lại file thuật toán ở mỗi lần chạy, nên sau khi sửa và lưu file `.py` bạn chỉ cần nhấn chạy lại. Nếu sửa `server.py`, phải khởi động lại máy chủ.

Khi sửa thuật toán, cần giữ bốn hàm `load_data`, `build_conflict_graph`, `dsatur`, `validate_schedule`. Để ghi được từng bước, hàm `dsatur` còn phải giữ lệnh `schedule[selected] = slot` và các biến `selected`, `max_sat`, `max_deg`, `neighbor_colors`, `slot`.

## 7. Xử lý lỗi

| Thông báo hoặc hiện tượng | Cách xử lý |
|---|---|
| Không tìm thấy lệnh `python` | Cài lại Python và chọn thêm vào PATH |
| Không mở được `127.0.0.1:8000` | Kiểm tra `server.py` còn đang chạy |
| Cổng 8000 đang được sử dụng | Đóng chương trình đang dùng cổng, hoặc đổi `PORT` trong `server.py` |
| Không tìm thấy `index.html` | Đặt file cùng thư mục với `server.py` |
| Không tìm thấy `exam_scheduling_dsatur.py` | Đặt file cùng thư mục và kiểm tra đúng tên |
| Bạn chưa chọn file JSON hoặc nạp dữ liệu mẫu | Chọn file hoặc nhấn **Nạp dữ liệu mẫu** |
| Lỗi đọc hoặc phân tích JSON | Kiểm tra dấu phẩy, ngoặc và ngoặc kép |
| JSON cần có danh sách `courses` hoặc `students` | Bổ sung danh sách còn thiếu |
| Lỗi chỉ hiện `'id'`, `'name'` hoặc `'student_id'` | Có bản ghi thiếu trường tương ứng |
| Không có môn học hợp lệ | Thêm ít nhất một môn vào `courses` |
| File Python thiếu hàm | Khôi phục đủ bốn hàm ở Mục 6 |
| Không thể ghi nhận từng bước | Khôi phục lệnh `schedule[selected] = slot` trong `dsatur` |
| `Failed to fetch` hoặc không gửi được yêu cầu | Mở giao diện qua `http://127.0.0.1:8000` và kiểm tra máy chủ |
| Giao diện vẫn còn ô chọn file `.py` | Thay đủ file mới, khởi động lại máy chủ và nhấn `Ctrl + F5` |

## 8. An toàn và phạm vi

Máy chủ chỉ lắng nghe trên `127.0.0.1` và không nhận mã Python từ giao diện. Máy chủ vẫn thực thi file `exam_scheduling_dsatur.py` trong thư mục, vì vậy chỉ dùng file bạn tin tưởng. Không công khai máy chủ ra mạng nếu chưa có biện pháp bảo vệ.

Chương trình chỉ xét ràng buộc không trùng ca. Phòng thi, sức chứa, ngày giờ, thời lượng và thời gian nghỉ chưa được tính đến. DSATUR là heuristic nên không bảo đảm số ca thi luôn là ít nhất.
