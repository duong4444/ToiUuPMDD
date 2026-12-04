# Tiến độ triển khai Nhóm 9

Cập nhật ngày 01/12/2026. Đề tài **Tối ưu dung lượng APK và cấu hình phân phối mô-đun trên Android 17** đã hoàn tất bốn phase kỹ thuật và báo cáo tổng kết 29 trang. Kịch bản demo đã được diễn tập trên AVD. [Đề cương và kế hoạch](<đề-cương-và-kế-hoạch-nhóm-9.md>) · [Báo cáo tổng kết](<báo-cáo-nhóm-9-android-17.docx>)

| Phase | Trạng thái | Đầu ra đã triển khai và kiểm chứng |
| --- | --- | --- |
| 1 · Ứng dụng nền và pilot | Hoàn tất | App Sổ bảo trì đọc danh mục JSON, kiểm tra theo checklist và lưu nháp, hoàn tất ca, xem lịch sử bằng Room. Đã cài và mở lại mô-đun tài liệu trên Android 17. [Pilot Android 17](<../Lưu trữ Tối ưu phần mềm di động/nhom12-android/artifacts/pilot/android17-smoke.json>) |
| 2 · Ba mô-đun và tối ưu APK | Hoàn tất | Có tài liệu, chẩn đoán theo cây quyết định và xuất PDF có ảnh. Đã dựng, dựng lại và kiểm thử chức năng bốn APK A/B/C/D trên AVD Android 17. [Bảng dung lượng](nhom9-demo/ket-qua-nghien-cuu/sizes.csv) · [Kết quả kiểm thử](<../Lưu trữ Tối ưu phần mềm di động/nhom12-android/artifacts/release-matrix/verification.json>) |
| 3 · Bộ chọn phân phối | Hoàn tất | Dựng đủ tám AAB từ bản D và đo 27 trạng thái tải tích lũy. CLI chọn theo ngân sách, yêu cầu ngoại tuyến và p95. Đã so với đối chứng tần suất trên tập đánh giá riêng và kiểm tra hành vi cài split của P001/P100 trên AVD. [Kết quả mô phỏng](nhom9-demo/ket-qua-nghien-cuu/comparison.csv) · [Kiểm thử cài split](<../Lưu trữ Tối ưu phần mềm di động/nhom12-android/artifacts/delivery-smoke/android17-smoke.json>) |
| 4 · Đo lặp và demo | Hoàn tất | Đã chạy 40 lượt cài sạch và tính trung vị, p90 cho mở lần đầu và mở lại. Diễn tập đạt ba ca gồm ngoại tuyến, lỗi thiếu split và thử lại, chạm lặp rồi quay lại app. Có kịch bản 8 phút và ZIP bàn giao. [Kịch bản demo](nhom9-demo/README.md) · [Biên bản diễn tập](nhom9-demo/artifacts/presentation/rehearsal/android17-demo.json) |

## Số liệu đã chốt

- **APK A → D** giảm từ 7.828.025 xuống 1.286.584 byte, tương đương **83,56%**. C và D bằng nhau về kích thước toàn APK. Lượt dựng kiểm chứng khớp SHA-256 ở cả bốn bản. [Bảng kích thước](nhom9-demo/ket-qua-nghien-cuu/sizes.csv)
- **Mô phỏng bộ chọn** dùng 162 ca để chọn cấu hình và 156 ca riêng để đánh giá. p95 thấp hơn đối chứng **17,74%** và **32,39%** ở hai mức ngân sách ngoài cùng, với **4.190 byte** tải ban đầu tăng thêm ở mỗi mức. Ở mức giữa, hai phương án cùng chọn P110. [Biểu đồ p95](nhom9-demo/ket-qua-nghien-cuu/budget-p95.png)
- **Đo lặp trên AVD** có **260/280 phép đo đủ mốc**. Sáu thao tác thiếu mốc chạm và 14 bước phụ thuộc được ghi là bỏ qua. PDF mở lần đầu có trung vị **568 ms** khi cài sẵn và **3.261 ms** khi cài theo nhu cầu từ split cục bộ. [Bảng đo](nhom9-demo/ket-qua-nghien-cuu/summary.csv) · [Dữ liệu từng bước](<../Lưu trữ Tối ưu phần mềm di động/nhom12-android/artifacts/android17-benchmark/samples.csv>)

## Báo cáo tổng kết

- [x] Hoàn thiện báo cáo Word 29 trang, trả lời ba câu hỏi nghiên cứu bằng bảng, biểu đồ và log thực nghiệm.
- [x] Hoàn thiện phần thảo luận. Hướng dẫn tái lập nằm trong README của dự án thực nghiệm lưu riêng. Báo cáo trình bày riêng ước tính tải từ bundletool, mô phỏng mạng và số đo mở mô-đun trên AVD Android 17.

[Bản trình diễn trên lớp](nhom9-demo/README.md) · [Gói bằng chứng thực nghiệm](<../Lưu trữ Tối ưu phần mềm di động/nhom12-android/artifacts/nhom9-demo-android17.zip>) · [Hướng dẫn tái lập số liệu](<../Lưu trữ Tối ưu phần mềm di động/nhom12-android/README.md>)
