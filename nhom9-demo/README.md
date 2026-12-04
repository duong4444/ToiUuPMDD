# Kịch bản trình diễn Nhóm 9

**Nhóm 9 · Lớp L01**  
**Tối ưu dung lượng APK và cấu hình phân phối mô-đun trên Android 17**

Mở thư mục `nhom9-demo` khi trình bày. Ứng dụng hiện tên **Sổ bảo trì · Nhóm 9**, dùng mã gói `vn.nhom9.baotri` và chạy trên AVD `Nhom9_API37`. Nếu cần mở mã nguồn, mở chính thư mục này trong Android Studio. Tên dự án Gradle là `Nhom9Maintenance`.

## Chuẩn bị trước buổi báo cáo

Chạy lệnh sau từ thư mục này để cài sạch và mở cấu hình P001. Script tạo AVD riêng khi cần, chỉ đặt lại ứng dụng demo trên AVD đó và xác nhận Android 17/API 37. Máy trình bày cần Android SDK, ảnh hệ thống API 37, Java và Python.

```powershell
.\run-demo.ps1
```

## Trình tự 8 phút

| Thời gian | Nội dung | Tệp hoặc màn hình cần mở |
| --- | --- | --- |
| 0:00–1:00 | Giới thiệu Nhóm 9. Mở Bơm tuần hoàn, đánh dấu và hoàn tất checklist. | Trang chủ Sổ bảo trì hiện nhãn Nhóm 9, AVD chạy API 37. |
| 1:00–3:00 | Minh họa R8 và thu gọn tài nguyên trong APK Analyzer. | Mở [D Nhóm 9](apk-analyzer/D-nhom9.apk) rồi so với [A Nhóm 9](apk-analyzer/A-nhom9.apk). Đọc số đã ghi trong báo cáo từ [bảng A/B/C/D của nghiên cứu](ket-qua-nghien-cuu/sizes.csv). |
| 3:00–5:00 | Chạy bộ chọn ở hai mức ngân sách. Chỉ ra cấu hình và mô-đun cài sẵn. | Mở đầu ra của lệnh bên dưới hoặc [bảng so sánh](ket-qua-nghien-cuu/comparison.csv). |
| 5:00–7:00 | Mở PDF cài sẵn trên P001. Tạo lỗi thiếu split chẩn đoán, trả split và bấm Thử lại. | Checklist giữ nguyên, chẩn đoán mở sau khi thử lại. |
| 7:00–8:00 | Kết luận theo ba câu hỏi nghiên cứu. | [Biểu đồ p95 mô phỏng](ket-qua-nghien-cuu/budget-p95.png) · [Biểu đồ đo trên Android 17](ket-qua-nghien-cuu/tap-to-ready.png). |

### Lệnh trình bày bộ chọn

```powershell
python -B .\tools\select_delivery.py --budget 1088500 --budget 1096000 --output artifacts/demo-selector
```

Mở `artifacts/demo-selector/selection.json` ở trường `build_flags`. Ở mức 1.088.500 byte, bộ chọn trả P001 cài sẵn PDF. Ở mức 1.096.000 byte, bộ chọn và đối chứng cùng chọn P110.

### Lệnh trình diễn lỗi và thử lại

Mở ca nháp mới, đánh dấu một mục và lưu. Chạy lệnh đầu trước khi mở chẩn đoán lần đầu. Sau khi màn hình hiện lỗi −2, chạy lệnh thứ hai và bấm **Thử lại**.

```powershell
.\run-demo.ps1 -Action HoldDiagnosis
.\run-demo.ps1 -Action RestoreDiagnosis
```

Đã diễn tập trên Android 17/API 37. [Ảnh trang chủ](artifacts/presentation/nhom9-trang-chu.png) · [Biên bản diễn tập](artifacts/presentation/rehearsal/android17-demo.json)

## Đối chiếu với báo cáo

Các tệp trong `ket-qua-nghien-cuu` được sao nguyên từ đợt thực nghiệm của Nhóm 9. Các APK trong `apk-analyzer` và APK set cài trên AVD là bản dựng lại từ mã nguồn Sổ bảo trì với định danh Nhóm 9. Đọc dung lượng của APK minh họa trong APK Analyzer và trích số liệu đã công bố từ bảng nghiên cứu. [So sánh APK trong Android Studio](https://developer.android.com/studio/debug/apk-analyzer#compare_files)

Số nhóm chính thức là 9. Một số định danh kỹ thuật trong hồ sơ đo gốc được đặt khi bắt đầu triển khai. Hồ sơ gốc được lưu ngoài thư mục môn học và giữ đúng APK và log đã dùng để đối chiếu kết quả. [Gói bằng chứng thực nghiệm](<../../Lưu trữ Tối ưu phần mềm di động/nhom12-android/artifacts/nhom9-demo-android17.zip>)
