# Năng suất chuyền may

Ứng dụng dùng Streamlit làm giao diện và gọi facade Python `services.py` trực tiếp. Không có HTTP API, CORS hay backend server riêng. Trang được dựng bằng component hai chiều `st.components.v2` có trong Streamlit 1.66.1.

## Cài đặt và kiểm thử

```powershell
Set-Location <thư mục chứa repo>
python -m pip install -r requirements.txt
python -m streamlit run app.py --server.address 127.0.0.1
```

Mở `http://127.0.0.1:8501`. Component dùng CSS, HTML và JavaScript cục bộ trong `frontend/`; không cần lệnh build, Node runtime, Tailwind CDN hay Google Fonts để chạy.

Git không lưu thư mục `runtime/`. Khi dự báo lần đầu, ứng dụng tự huấn luyện và lưu model VNĐ từ workbook vận hành. Ứng dụng tự huấn luyện lại nếu model thiếu, hỏng, không tương thích hoặc fingerprint dataset thay đổi; không cần lệnh huấn luyện riêng. Nếu dataset không đủ điều kiện hoặc không ghi được `runtime/`, giao diện báo nguyên nhân cụ thể.

Frontend có hai trang theo quy tắc thiết kế trong `docs/thiet-ke/he-thong-thiet-ke/DESIGN.md`: dự báo tự động sau 300 ms dừng gõ, và thống kê quản trị với bộ lọc sản phẩm, biểu đồ, bảng chín trường. Nhân công nhập người cả ca cùng lựa chọn thêm một người nửa ca. Khi chưa đạt mục tiêu, hệ thống so sánh ba hướng điều chỉnh; hướng kết hợp cho phép giữ nguyên một thông số đã chạm trần và thay đổi ít nhất hai thông số còn lại.

```powershell
python -X utf8 -m pytest -q --basetemp=.tmp/pytest-final
```

Coverage giữ ngưỡng tối thiểu 90%. Workbook nguồn được đọc ở sheet đầu tiên và không bị ghi lại. SQLite không được dùng. Ứng dụng chỉ đọc dataset VNĐ trong `dataset/`. Tệp cùng tên ở thư mục cha (bản NDT gốc) bị bỏ qua.

Lần kiểm tra tích hợp gần nhất (26/11/2026): **869 passed, 0 failed, 0 skipped**, coverage backend **96,67%**, chạy mất 5 phút 44 giây. 92 test trong `tests/test_ui_browser.py` mở máy chủ Streamlit thật và điều khiển Edge headless (Playwright), gồm dự báo tự cập nhật, ba hướng điều chỉnh, lọc lịch sử, phân trang, lỗi nhập liệu, thiếu model và bố cục mobile 390 px.

## Dùng facade từ frontend

```python
from services import get_catalog, predict_shift, recommend_options, get_management_dashboard

catalog = get_catalog()
item = next(row for row in catalog["items"] if row["product"] == "Áo thun - Mẫu 02")

inputs = {
    "target": 0.8,       # tỷ lệ, không phải 80
    "smv": item["smv"],
    "workers": 30.5,     # 30 người cả ca + 1 người nửa ca
    "overtime": 60,       # tổng phút của cả tổ
    "bonus": 10000,       # VNĐ nguyên
    "idle": 0,            # phút nguyên
}

prediction = predict_shift(inputs)
options = recommend_options(inputs)
dashboard = get_management_dashboard(product=item["product"])
```

`get_catalog()` trả `items` gồm SKU, tên sản phẩm, SMV trung vị, các giá trị SMV quan sát được và cờ `has_multiple_smv`. Một SKU/sản phẩm có nhiều SMV không bị chọn ngẫu nhiên. `input_limits` và `recommendation_limits` nêu giới hạn, bước và đơn vị. `input_limits.bonus.typical` nêu khoảng thường gặp (phân vị 25–75 của các ca có thưởng) và tỉ lệ ca có thưởng, vì giới hạn trên bị kéo dài bởi vài ca ngoại lai.

Form có thể gửi trực tiếp `workers=30.5`, hoặc gửi `full_shift_workers=30` cùng `half_shift_workers=3`; facade quy đổi cặp trường đó thành `workers = 30 + 0,5 × 3 = 31,5`. Mỗi người làm nửa ca tính 0,5 lao động (4 giờ trên ca 8 giờ). Cả hai số phải là số nguyên không âm. Catalog trả `converted_workers_max` (89), là trần của số lao động quy đổi.

`predict_shift(inputs)` trả các trường đã kiểm tra `inputs`, `raw`, `value`, `clipped`, `achieved`, `status`, `difference_to_target`, `shortfall` và `surplus`. `value` là tỷ lệ; dự báo âm được kẹp về 0, không kẹp trên ở 1. Thiếu trường, chuỗi số, boolean, số không hữu hạn, workers ngoài bước 0,5, bonus không nguyên hoặc thời gian không nguyên đều phát sinh `ValueError`. Số 0 hợp lệ cho tăng ca, tiền thưởng và máy dừng.

`recommend_options(inputs)` trả baseline và các hướng điều chỉnh. Nhân lực, tăng ca và tiền thưởng được tìm đến trần cho phép; mỗi hướng đơn lẻ chọn thay đổi nhỏ nhất đạt mục tiêu. Phương án kết hợp luôn tăng tăng ca, đồng thời tìm phối hợp với nhân lực và tiền thưởng; nếu đạt mục tiêu, chọn mức can thiệp nhỏ nhất trong các ứng viên đã xét. Nếu không thể đạt mục tiêu trong các trần này, hệ thống trả phương án có dự báo cao nhất cùng phần còn thiếu. Các ứng viên được dự báo theo lô. Đây không phải tối ưu toàn cục hay khẳng định quan hệ nhân quả. Hướng không cải thiện hoặc hết khoảng điều chỉnh trả `available=False` cùng lý do.

`get_management_dashboard(product=None)` trả `kpis`, `charts`, `history` và chất lượng dữ liệu trong cùng phạm vi bộ lọc. KPI gồm số ca hợp lệ, actual trung bình không trọng số, tỷ lệ actual >= target và tổng phút máy dừng. Biểu đồ so sánh target/actual theo sản phẩm kèm số quan sát và scatter tiền thưởng VNĐ/actual kèm target, sản phẩm, dòng nguồn. Ba biểu đồ khác dùng cùng bộ lọc: `overtime_vs_actual` (scatter phút tăng ca/actual, đặt cạnh scatter tiền thưởng; giao diện tính hệ số Pearson), `idle_by_product` (phút máy dừng và tỷ lệ theo sản phẩm, giảm dần; dataset không có loại máy nên không chia theo loại máy) và `actual_distribution` (histogram actual, bin 0,05, cùng trung bình, trung vị, độ lệch chuẩn, p10, p90 và tỷ lệ ca dưới mục tiêu). Giao diện làm tròn tiền thưởng về VNĐ nguyên khi hiển thị; dữ liệu `history` vẫn giữ nguyên. Bảng giữ đủ chín trường đã chuẩn hóa cùng `source_row`; ngày ca không được thêm vì workbook không có ngày gốc. Lọc rỗng trả count 0, các KPI không xác định là `None` và các mảng rỗng.

Các hàm facade không phụ thuộc Streamlit. Dataset và model đã nạp được giữ trong cache theo đường dẫn, kích thước và thời điểm sửa file. Mỗi dự báo chỉ kiểm tra metadata file và dùng model trong bộ nhớ; không mở Excel, quét toàn bộ dataset hoặc huấn luyện lại.

## Hợp đồng dữ liệu và đơn vị

Thứ tự estimator giữ nguyên: `target`, `smv`, `workers`, `overtime`, `bonus`, `idle`; biến đích là `actual`. Tỷ lệ `0.8` tương ứng 80%, SMV là phút/sản phẩm, workers là lao động quy đổi theo ca, overtime là tổng phút tăng ca của tổ, idle là phút máy dừng, bonus là VNĐ. SKU và tên sản phẩm chỉ thuộc catalog/dashboard, không đi vào estimator.

| Cột Excel | Trường nội bộ |
| --- | --- |
| Mã SKU (Sản phẩm) | `sku` |
| Tên sản phẩm (Đề xuất) | `product` |
| Năng suất mục tiêu(%) | `target` |
| Thời gian tạo sản phẩm (Phút) | `smv` |
| Thời gian tăng ca (Phút) | `overtime` |
| Tiền thưởng năng suất (VNĐ) | `bonus` |
| Thời gian máy nghỉ(Phút) | `idle` |
| Số công nhân(Người) | `workers` |
| Năng xuất thực tế (%) | `actual` |

Miền lịch sử và miền nhập ca mới là hai kiểm tra riêng. Lịch sử giữ nguyên các bonus VNĐ dạng thập phân trong workbook; không chuyển đổi hoặc làm tròn lại. Bản hiện tại không có workers lệch bước 0,5; nếu có, quality report sẽ liệt kê dòng đó nhưng không tự sửa dữ liệu. Input ca mới cần bonus VNĐ nguyên không âm, phút tăng ca/máy dừng nguyên không âm, và workers theo bước 0,5. Bonus intake tối đa được làm tròn lên bậc 50.000 VNĐ từ giá trị lớn nhất trong lịch sử hợp lệ, có chặn cấu hình 1.000.000 VNĐ.

`source_hashes.json` giữ checksum nguồn ban đầu, không được thay bằng checksum vận hành. `dataset/operational_manifest.json` ghi riêng hai checksum. Bản nguồn ban đầu có SHA-256 `27a73111854ce55870811bbd12c49733576fec57b240c98c585aef356446466c`; workbook vận hành VNĐ hiện tại có SHA-256 `ace6233930cc623fe5abb20d0747fad068b6ae931480df2fe2f507fb73337bcd`. Đối chiếu với workbook trong Git cho thấy chỉ header/giá trị tiền thưởng đổi; tám cột còn lại giữ nguyên. Backend không nhân tỷ giá.

## Huấn luyện và tương thích model

Hệ thống chỉ dùng một mô hình: hồi quy tuyến tính (`LinearRegression` của scikit-learn). `model.train(frame)` chia nhóm đầu vào bằng GroupShuffleSplit 80/20, seed 42, rồi đánh giá bằng GroupKFold năm phần trên tập học. Test chỉ báo cáo đánh giá cuối. Gói model có thuật toán khác (ví dụ Random Forest) bị từ chối và cần huấn luyện lại. `model.activate(bundle)` ghi nguyên tử và giữ model trước tại `runtime/model.previous.joblib`.

Gói mới mang schema version, đơn vị `VND`, fingerprint dataset, thứ tự feature, thuật toán, cấu hình chia tập và chỉ số đánh giá. Model cũ thiếu bằng chứng schema/đơn vị vẫn được giữ và đọc để kiểm tra, nhưng dự báo bị chặn với thông báo cần huấn luyện model mới. Chỉ nạp joblib từ nguồn tin cậy.

## Kết quả đo

Huấn luyện trên 1.197 dòng hợp lệ, 957 dòng train và 240 dòng test. MAE/RMSE dùng tỷ lệ năng suất; R² không có đơn vị.

| Mô hình | CV RMSE TB | CV MAE TB | CV R² TB | Test MAE | Test RMSE | Test R² |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Linear Regression | 0,15344 | 0,10899 | 0,21037 | 0,12109 | 0,16569 | 0,11398 |

Test R² là 0,11398: mô hình giải thích khoảng 11% biến động năng suất. Sai số test RMSE tương đương khoảng 16,57 điểm phần trăm năng suất. Kết quả này mô tả độ khớp trên split đã ghi trong metadata, không chứng minh quan hệ nhân quả.

| Đo sau khi nạp model | Median | Trung bình |
| --- | ---: | ---: |
| Một dự báo `predict_shift` | 4,81 ms | 5,29 ms |
| Sinh ba phương án `recommend_options` | 43,79 ms | 43,70 ms |

Huấn luyện và CV mất **1,67 giây**. Các thời gian dự báo lấy trên cùng một máy, sau một lần warm-up; 100 dự báo đơn và 10 lần sinh phương án. Kiểm thử: **869 passed**, coverage backend **96,67%** (ngưỡng 90%). `tests/test_performance.py` giữ giới hạn thô khoảng 10 lần số đo: `predict_shift` dưới 50 ms, `recommend_options` dưới 0,5 giây, dashboard dưới 1 giây, huấn luyện dưới 20 giây. Giải thích chi tiết từng con số nằm trong `docs/ketqua-kiem-thu.md`.

## Giao diện Streamlit

`app.py` điều phối hai trang và state theo `st.session_state`. `frontend_component.py` nạp các tài sản tĩnh và mount `st.components.v2.component` với một key ổn định. JavaScript chỉ quản lý tương tác, chuỗi đang gõ, debounce 300 ms và cách vẽ dữ liệu backend; mọi dự báo, phương án và thống kê đều do `ui_adapter.py` gọi qua `services.py`. Khi nhập liệu sai hoặc chưa đủ, adapter không gọi dự báo. Component giữ catalog ở phía trình duyệt sau lần truyền đầu; lịch sử dashboard chỉ được đưa vào payload khi đang xem trang quản trị.

Mục tiêu trên form nhập theo phần trăm (ví dụ `80`) và adapter đổi thành tỷ lệ `0.8`. SMV lấy từ catalog. Người dùng nhập riêng số người làm cả ca và số người làm nửa ca (số nguyên, để trống nghĩa là 0); facade nhận cặp `full_shift_workers`/`half_shift_workers` để quy đổi sang `workers` theo bước 0,5. Tăng ca nhập theo phút mỗi người và chỉ nhân với số người làm cả ca; người làm nửa ca không có tăng ca. Tăng ca và máy dừng là phút nguyên; tiền thưởng là VNĐ nguyên. Chuỗi rỗng được giữ riêng, không biến thành 0; parser hỗ trợ dấu phẩy thập phân và dấu chấm phân cách hàng nghìn theo cách nhập Việt Nam.

Trang dự báo không huấn luyện model khi mở. `services.predict_shift` chỉ chạy khi mọi trường hợp lệ. Nếu model thiếu, sai schema/đơn vị VNĐ hoặc dataset không khớp fingerprint, giao diện báo model/dữ liệu chưa sẵn sàng; không thay bằng số giả hay model cũ. Khi dự báo chưa đạt mục tiêu, component gửi sự kiện revision hiện tại để Python gọi `services.recommend_options` ở lượt riêng. Kết quả cũ bị bỏ qua nếu thông số đã đổi.

### Font chữ

Giao diện dùng ba họ font, mỗi họ một vai trò. Cả ba đều có bộ ký tự tiếng Việt (`vietnamese` và `latin`) và giấy phép SIL OFL:

| Vai trò | Font | Dùng cho |
|---|---|---|
| Chữ thường | Be Vietnam Pro | Nhãn, đoạn văn, nút, ô nhập |
| Tiêu đề | Source Serif 4 | Tên trang, tiêu đề thẻ, tên thương hiệu |
| Số liệu | JetBrains Mono | Số, mã SKU, bảng lịch sử |

Tệp `woff2` nằm ở `static/fonts/` kèm `fonts.json` và văn bản giấy phép; ứng dụng không gọi mạng để tải font. Streamlit phục vụ thư mục này nhờ `enableStaticServing` trong `.streamlit/config.toml`, nên **phải chạy `streamlit run app.py` từ thư mục dự án**. `app.js` đăng ký font bằng `FontFace` API vì `@font-face` không hoạt động trong shadow DOM. Không nhúng font vào chuỗi JS: Streamlit gửi lại chuỗi này mỗi lần chạy lại, nhúng font làm mỗi lần nhập liệu nặng thêm khoảng 320 KB. Chữ nghiêng (ghi chú dưới biểu đồ) hiện hiển thị thẳng vì không đóng gói kiểu nghiêng.

Không cần dependency frontend bổ sung; phiên bản `streamlit==1.66.1` trong `requirements.txt` cung cấp component API hai chiều. Kiểm thử adapter và nghiệp vụ bằng `python -X utf8 -m pytest -q --basetemp=.tmp/pytest-final` (coverage backend tối thiểu 90%); kiểm tra cú pháp JavaScript bằng `node --check frontend/app.js` với Node hỗ trợ ES modules.

