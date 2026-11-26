## Kết luận

- Tất cả **869 test đạt**. Không có test lỗi, lỗi chạy hay bị bỏ qua.
- Độ phủ mã (coverage) là **96,67%**. Ngưỡng yêu cầu là 90%, nên đạt.
- Không còn cảnh báo (warning) nào trong output.
- Thời gian chạy: **344,80 giây** (5 phút 44 giây).

python -X utf8 -m pytest -q
```

- `-X utf8` ép Python dùng UTF-8, tránh lỗi tiếng Việt trên Windows.
- `-q` rút gọn output.
- Cấu hình nằm trong `pytest.ini` và `.coveragerc`. Pytest tự đo coverage và tự báo lỗi nếu tổng coverage dưới 90%.

## Cách đọc output

| Phần của output | Ý nghĩa |
|---|---|
| Mỗi dấu chấm `.` | Một test đạt |
| `F` / `E` / `s` | Test lỗi / lỗi khi chạy / bị bỏ qua. Lần này không có ký tự nào |
| `[ 8%]` … `[100%]` | Tiến độ của cả bộ test |
| Bảng `tests coverage` | Mức độ code được test chạy tới (xem mục dưới) |
| Dòng cuối `869 passed` | Kết luận: số test đạt và thời gian chạy |

## Số test theo từng nhóm

Số liệu lấy từ báo cáo JUnit của chính lần chạy này. Tổng các nhóm là 869.

| File test | Số test | Thời gian | Kiểm tra gì (theo tên file) |
|---|---|---|---|
| `test_ui_adapter.py` | 560 | 0,7 giây | Lớp chuyển dữ liệu giữa backend và giao diện |
| `test_ui_browser.py` | 92 | 311,6 giây | Mở Streamlit thật và điều khiển Edge không giao diện (Playwright) |
| `test_core.py` | 79 | 3,5 giây | Đọc dữ liệu, kiểm tra dữ liệu, huấn luyện và lưu model |
| `test_services.py` | 39 | 2,9 giây | Các hàm dự báo, gợi ý phương án và thống kê quản trị |
| `test_app_state.py` | 31 | 1,0 giây | Trạng thái của ứng dụng Streamlit |
| `test_ui_adapter_edges.py` | 29 | 0,04 giây | Các trường hợp biên của lớp chuyển dữ liệu |
| `test_fonts.py` | 27 | 0,3 giây | Font đóng gói, gồm ký tự tiếng Việt |
| `test_source.py` | 5 | 0,3 giây | Đường dẫn dataset và khớp checksum dataset VNĐ |
| `test_performance.py` | 4 | 3,2 giây | Giới hạn thời gian (xem mục dưới) |
| `test_frontend_css.py` | 3 | 0,005 giây | Quy tắc CSS của giao diện |

**Vì sao chạy mất gần 6 phút:** 92 test trình duyệt chiếm 311,6 giây, khoảng 90% tổng thời gian. Mỗi test phải khởi động trang và chờ giao diện vẽ xong. Test chậm nhất là `test_initial_forecast_page_has_empty_state_and_navigation` (24 giây), vì nó gồm cả lần khởi động đầu.

## Coverage

Coverage cho biết tỷ lệ câu lệnh mà test đã chạy tới. Nó **không** chứng minh code đúng. Nó chỉ cho thấy phần nào chưa từng được test chạy qua.

| File | Số câu lệnh | Chưa chạy tới | Coverage | Dòng chưa chạy tới |
|---|---|---|---|---|
| `config.py` | 26 | 0 | 100% | |
| `frontend_component.py` | 14 | 0 | 100% | |
| `app.py` | 189 | 1 | 99% | 308 |
| `ui_adapter.py` | 158 | 2 | 99% | 67, 80 |
| `services.py` | 241 | 4 | 98% | 110, 389-390, 418 |
| `model.py` | 202 | 13 | 94% | 39, 69, 74, 80, 166, 170, 189, 200, 221, 252-253, 263, 291 |
| `data.py` | 162 | 13 | 92% | 52-53, 57-58, 114-116, 126-128, 138, 194, 205-206 |
| **Tổng** | **992** | **33** | **97%** (96,67%) | |

- `data.py` và `model.py` thấp nhất, nhưng vẫn trên 90%.
- Tôi chưa đọc 33 dòng này. Chưa rõ chúng là nhánh xử lý lỗi hay code thừa.
- Báo cáo chi tiết dạng web nằm trong thư mục `htmlcov/`. Thư mục này do máy sinh và không được Git lưu.

## Test hiệu năng

`test_performance.py` đặt giới hạn thô, khoảng 10 lần số đo thông thường. Mục đích là bắt thay đổi làm chậm bất thường. Test không đo chính xác.

| Thao tác | Giới hạn | Số đo ở máy phát triển |
|---|---|---|
| Huấn luyện model kèm kiểm định chéo | dưới 20 giây | khoảng 0,9 giây |
| `predict_shift` (trung vị 30 lần) | dưới 50 ms | khoảng 2 ms |
| `recommend_options` (trung vị 5 lần) | dưới 0,5 giây | khoảng 35 ms |
| `get_management_dashboard` (trung vị 5 lần) | dưới 1 giây | khoảng 140 ms |

Các số đo trong cột cuối lấy từ lần chạy trước. Lần này test chỉ xác nhận đạt giới hạn. Máy đang quá tải có thể làm test fail giả.

## Những gì kiểm thử này không chứng minh

- **Chất lượng dự báo.** Theo `README.md`, R² trên tập test là khoảng 0,11 và RMSE khoảng 0,166. Không test nào đặt ngưỡng cho các số này. Nếu mô hình tệ đi, test vẫn đạt.
- **File dữ liệu gốc (bản NDT) ở thư mục cha còn nguyên.** Test đối chiếu checksum với file đó đã được xóa. Dataset VNĐ đóng gói trong repo vẫn được kiểm checksum.
- **Mọi môi trường.** Test trình duyệt chỉ chạy với Microsoft Edge trên Windows.

## Thay đổi cấu hình trong lần này

- `pytest.ini` và `.coveragerc`: bỏ module `analysis` (project không có module này). Việc này xóa cảnh báo coverage.
- `pytest.ini`: thêm một bộ lọc chỉ tắt cảnh báo `CallSpec2` của thư viện `anyio`. Khi nâng lên pytest 10 mà `anyio` chưa sửa, hãy nâng `anyio`.
- `tests/test_source.py`: xóa test `test_protected_source_files_unchanged` (luôn bị bỏ qua vì thiếu file ngoài repo).
- `tests/test_performance.py`: thêm 4 test hiệu năng.
