# SmartRiver Weir-Jump Analyzer v2.2 (KLORCE)

Ứng dụng phân tích cơ chế chuyển đổi trạng thái nối tiếp tiêu năng và kiểm toán ổn định kết cấu – nền móng đập dâng dưới tác động của hạ thấp mực nước hạ du (Đề tài cấp Nhà nước KC08.15/21-30).

## Điểm cập nhật trong phiên bản v2.2
- **Bổ sung Tab 5 (`Cơ sở Phương pháp luận`):** Trình bày đầy đủ hệ phương trình giải tích `(1)–(7)`, ý nghĩa các tham số thủy lực – kết cấu và bảng ma trận phân định 04 vùng trạng thái vận hành theo điều kiện kép `(σj, Lj/Lb)`.
- **Tích hợp logo `klorce.png` ở góc trên bên trái giao diện:** Tự động nhận diện tệp `klorce.png` và hiển thị đồng thời ở đầu thanh điều khiển bên trái (Sidebar) và góc trái thanh tiêu đề chính (Header Banner).

## Hướng dẫn cài đặt và chạy
1. Đặt tệp logo **`klorce.png`** của Phòng Thí nghiệm trọng điểm Quốc gia về động lực học sông biển vào thư mục này (cùng cấp với `app.py`).
2. Chạy lệnh:
```bash
pip install -r requirements.txt
streamlit run app.py
```
