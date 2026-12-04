# Đề cương và kế hoạch triển khai Nhóm 9

**Đề tài đã chốt**  
**Tối ưu dung lượng APK và cấu hình phân phối mô-đun trên Android 17**

Nhóm 9 xây dựng một ứng dụng bảo trì thiết bị có phần nghiệp vụ cài sẵn và ba mô-đun mở rộng. Đề tài có hai thí nghiệm chính. Thí nghiệm **A/B/C/D** đo mức giảm dung lượng APK theo từng bước tối ưu mã và tài nguyên. Thí nghiệm **phân phối mô-đun** giữ cấu hình tối ưu của bản D và kiểm chứng một công cụ chọn mô-đun cài sẵn theo ngân sách tải ban đầu, yêu cầu ngoại tuyến và độ trễ khi sử dụng. Sản phẩm gồm ứng dụng chạy trên Android 17, bốn APK đối chứng, công cụ chọn cấu hình, dữ liệu đo và một demo có thể chạy lại.

## 1. Đề cương nghiên cứu

| Câu hỏi | Đối chứng | Bằng chứng cần thu |
| --- | --- | --- |
| **RQ1. R8, thu gọn tài nguyên và thu hẹp quy tắc keep giảm dung lượng gói bao nhiêu?** | A → B, B → C, C → D và A → D với cùng mã nguồn và cách đóng gói | Byte của APK, DEX, tài nguyên và kết quả kiểm thử chức năng từng bản |
| **RQ2. Với cùng giới hạn dung lượng tải ban đầu, chọn mô-đun theo cả luồng nghiệp vụ có giảm thời gian chờ so với chọn theo tần suất mở không?** | Cùng cấu hình R8 của D, so bộ chọn của nhóm với phương án theo tần suất và hai mốc cài sẵn toàn bộ, tải theo nhu cầu toàn bộ | Dung lượng tải ước tính theo thiết bị, tổng thời gian chờ mô-đun theo ca, tập ca đánh giá giữ riêng và các trường hợp không có cấu hình khả thi |
| **RQ3. Cấu hình được chọn vận hành thế nào khi người dùng mở, tải lỗi, thử lại và quay lại tính năng?** | Chạy cùng kịch bản trên các bản phân phối được chọn, với trạng thái mô-đun đã cài hoặc chưa cài được xác nhận trước mỗi lượt | Log vòng đời yêu cầu, thời gian từ chạm đến nội dung sẵn sàng, mã lỗi, tỷ lệ hoàn tất và bằng chứng phần nghiệp vụ cốt lõi vẫn dùng được |

Giả thuyết của RQ1 là từng bước sẽ tạo ra mức giảm khác nhau ở mã và tài nguyên. RQ2 dự kiến có lợi nhất khi một mô-đun nặng xuất hiện trong các ca nhiều bước, dù tần suất mở riêng của nó thấp. Các giả thuyết được kiểm tra bằng số liệu, kể cả khi mức chênh bằng 0 hoặc phương án theo tần suất cho kết quả tương đương.

**Đóng góp của nhóm** gồm quy trình đo APK theo từng can thiệp, công cụ chọn cấu hình phân phối theo chuỗi thao tác có ràng buộc, và bộ kiểm thử trên Android 17 để đối chiếu kết quả của công cụ với hành vi ứng dụng. Việc đặt quyết định ở bản phát hành tạo hướng nghiên cứu riêng so với tối ưu giao diện, điều phối khi ứng dụng đang chạy, lập lịch worker và dự đoán tải trước nội dung trong các báo cáo mẫu. Nhóm 4 dùng R8 trong bản release của ứng dụng thẻ sinh viên. Nhóm 9 đo riêng tác động từng cấu hình APK và đánh giá chính sách phân phối mô-đun. [Phân tích các báo cáo nhóm](<báo-cáo-các-nhóm-research.md>) · [Báo cáo Nhóm 4](<báo cáo các nhóm/Nhóm4_Tối_ưu_hiệu_năng_và_bảo_mật_app_thẻ_sinh_viên.docx>) · [Thông tin môn học](<thông tin về môn học.md>)

## 2. Sản phẩm và kiến trúc

Phát triển ứng dụng mới bằng Kotlin và Jetpack Compose. Luồng chính là chọn thiết bị, mở một ca bảo trì, điền checklist, lưu kết quả và xem lịch sử. Một ca có thể tiếp tục sang tra tài liệu, chẩn đoán lỗi và xuất biên bản. Lưu dữ liệu cục bộ bằng Room. Dùng bộ dữ liệu thiết bị, tài liệu, kết quả chẩn đoán và ảnh mẫu cố định theo phiên bản để mọi bản release chạy cùng nghiệp vụ.

| Thành phần | Nội dung | Điều kiện nghiệm thu |
| --- | --- | --- |
| Ứng dụng cơ sở | Danh sách thiết bị, nhập danh mục kiểm kê từ JSON, checklist, lịch sử, lưu ca, điều hướng và quản lý yêu cầu cài mô-đun | Trên một lượt cài mới, hoàn tất một ca cơ bản ngoại tuyến và mở lại dữ liệu sau khi khởi động lại app |
| Mô-đun tài liệu | Chỉ mục tài liệu, trình đọc PDF hoặc sơ đồ, bộ tài liệu kỹ thuật mẫu | Mở đúng tài liệu theo mã thiết bị và quay lại ca đang làm |
| Mô-đun chẩn đoán | Cây quyết định theo triệu chứng, giao diện chọn nhánh, lưu kết quả vào ca | Bộ đầu vào cố định đi đến đúng nhánh và giữ câu trả lời khi quay lại |
| Mô-đun PDF | Mẫu biên bản, ghép dữ liệu checklist và ảnh, trình tạo PDF | Xuất được tệp chứa đúng mã ca, kết quả kiểm tra, nội dung tiếng Việt và ảnh |

Dùng ứng dụng cơ sở làm điểm vào và kho dữ liệu dùng chung. Cả ba dynamic feature phụ thuộc vào base. Các ca có thể gọi nhiều mô-đun nối tiếp, còn mỗi mô-đun đọc và ghi dữ liệu qua hợp đồng với base. Mã và tài nguyên riêng của từng tính năng nằm trong mô-đun tương ứng. Kiểm tra APK tách để phát hiện thư viện hoặc tài liệu của một tính năng bị đưa vào base ngoài dự kiến. [Play Feature Delivery và cấu trúc mô-đun](https://developer.android.com/guide/playcore/feature-delivery)

Lớp quản lý cài đặt kiểm tra mô-đun đã có trên thiết bị trước khi điều hướng. Nếu cần cài, lớp này theo dõi yêu cầu đến khi thành công, thất bại hoặc bị hủy. Cùng một yêu cầu đang chạy được dùng lại khi người dùng chạm hai lần. Giao diện hiển thị trạng thái chờ và nút thử lại khi thích hợp. Khi app tái tạo màn hình hoặc quay lại từ nền, đồng bộ lại danh sách mô-đun đã cài và trạng thái yêu cầu trước khi tiếp tục. Chỉ đánh dấu nội dung sẵn sàng sau khi tài nguyên và dữ liệu của tính năng đã hiện đúng. [Vòng đời yêu cầu on-demand và SplitCompat](https://developer.android.com/guide/playcore/feature-delivery/on-demand)

**Môi trường.** Chọn dòng AGP 9.2 cho thí nghiệm để dùng riêng hai cờ tối ưu. Khóa phiên bản cụ thể của AGP, Gradle, JDK, Kotlin, Room, thư viện Play Feature Delivery và bundletool sau khi chạy thử. Đặt `compileSdk = 37` và `targetSdk = 37` cho ma trận. Demo và kiểm thử bắt buộc chạy trên thiết bị hoặc AVD thực sự cài Android 17, API 37. [Tương thích AGP 9.2](https://developer.android.com/build/releases/agp-9-2-0-release-notes) · [Thiết lập Android 17 SDK](https://developer.android.com/about/versions/17/setup-sdk) · [Thiết bị và AVD Android 17](https://developer.android.com/about/versions/17/get)

## 3. Thí nghiệm tối ưu dung lượng APK A/B/C/D

### Các bản đối chứng

| Bản release | isMinifyEnabled | isShrinkResources | Quy tắc keep dành cho luồng động | Phép so sánh |
| --- | --- | --- | --- | --- |
| **A** | false | false | Cùng tệp cấu hình rộng, R8 chưa chạy | Kích thước APK gốc |
| **B** | true | false | Giữ rộng trong gói mô hình nhập JSON của ứng dụng | A → B đo phần thay đổi khi bật R8 |
| **C** | true | true | Cùng tệp quy tắc với B | B → C đo phần thay đổi khi bật thu gọn tài nguyên trên nền đã có R8 |
| **D** | true | true | Giữ đúng điểm vào, lớp hoặc thành phần được dùng qua reflection | C → D đo phần thay đổi khi thu hẹp keep, với cùng yêu cầu chức năng |

Dùng cấu hình tối ưu mặc định của AGP và cùng bộ quy tắc của thư viện cho B/C/D. Đặt quy tắc rộng ở phạm vi gói mô hình JSON do nhóm sở hữu. Xác định quy tắc hẹp từ các điểm thực sự được tìm bằng reflection, gồm kiểu dữ liệu, trường hoặc constructor tùy cách đọc JSON đã chọn. Kiểm tra quy tắc được thư viện cung cấp và dùng báo cáo R8 hoặc APK Analyzer để giải thích mẫu lớp nào bị giữ. Nếu quy tắc của thư viện đã bao phủ luồng động và C/D cho kết quả tương đương, báo cáo đúng mức chênh và giải thích bằng cấu hình hoặc nội dung DEX. [Bật R8 và thu gọn tài nguyên](https://developer.android.com/topic/performance/app-optimization/enable-app-optimization/) · [Phạm vi quy tắc keep](https://developer.android.com/topic/performance/app-optimization/keep-rules-overview)

### Tạo và phân tích APK

1. Dùng một commit, một bộ dữ liệu và thư viện, cùng SDK/ABI/ngôn ngữ cấu hình, cùng cấu hình ký thử nghiệm và cùng mã phiên bản cho bộ APK đối chứng cục bộ. Mỗi mô-đun đều đặt ở chế độ cài sẵn và có cùng thiết lập fusing trong cả bốn bản.
2. Sinh bốn AAB release bằng một lệnh build có tham số cấu hình. Từ mỗi AAB, dùng `bundletool build-apks --mode=universal` với cùng tham số ký, rồi lấy `universal.apk` từ từng APK set. Xác nhận cả ba mô-đun có `dist:fusing dist:include="true"` và xuất hiện trong APK universal trước khi đối chiếu kích thước.
3. Lưu SHA-256 của artifact để truy xuất. Đo kích thước tệp APK trên đĩa và dùng APK Analyzer cho tổng DEX, `res/`, `resources.arsc`, `assets/` và thư viện native nếu có. Giữ cách tính kích thước từng thành phần nhất quán giữa bốn bản. Ghi byte gốc, quy đổi MiB để trình bày. Phần đóng góp của từng mục trong ZIP có thể để ở cột riêng với kích thước toàn tệp.
4. Lặp một lượt build xác nhận trên cùng môi trường để phát hiện chênh lệch do cấu hình hoặc đầu vào. Mức giảm từng bước tính theo `100 × (byte trước − byte sau) / byte trước`. Tính thêm A → D để có mức giảm tổng. Diễn giải B → C là hiệu ứng bật thu gọn tài nguyên, vì ở pipeline tích hợp chênh lệch cũng có thể xuất hiện trong DEX. [Tạo APK universal bằng bundletool](https://developer.android.com/tools/bundletool) · [Đọc cấu trúc và kích thước với APK Analyzer](https://developer.android.com/studio/debug/apk-analyzer)

### Kiểm thử tương đương chức năng

Dùng UI Automator hoặc một APK kiểm thử riêng để chạy **trên chính APK release đã đo**. Cài từng APK lên thiết bị kiểm thử sạch, chạy lần lượt các kiểm tra dưới đây và lưu kết quả theo artifact. Chỉ dùng bản D trong thí nghiệm phân phối sau khi bộ kiểm thử của D đạt.

| Ca kiểm thử | Kết quả cần xác nhận trên A/B/C/D |
| --- | --- |
| Nhập JSON qua luồng dùng reflection | Tập mẫu có trường bình thường, giá trị mặc định và trường thiếu hợp lệ cho cùng đối tượng kết quả. So mã thiết bị, Unicode tiếng Việt và các giá trị mong đợi |
| Luồng cơ sở | Tạo ca, đánh dấu checklist, lưu và đọc lại cùng nội dung sau khi khởi động lại |
| Tài liệu và chẩn đoán | Đúng tài liệu theo thiết bị, đúng nhánh và đúng dữ liệu ghi về ca |
| Xuất PDF | Tạo được tệp, đọc lại đúng văn bản nghiệp vụ, số trang và ảnh cần có. Các kiểm tra nội dung cho phép metadata thời gian của tệp thay đổi |
| Ngoại tuyến | Checklist và lịch sử hoạt động khi mạng tắt, kể cả sau khi mở app lại |

Nếu B/C/D làm sai một ca, giữ log và artifact của lần đó để chẩn đoán. Khi sửa quy tắc hoặc mã, gắn commit mới, dựng và đo lại ma trận cùng điều kiện. [Kiểm thử thao tác bằng UI Automator và benchmark ngoài tiến trình app](https://developer.android.com/topic/performance/views/benchmarking/macrobenchmark-control-app-views)

## 4. Bộ chọn cấu hình phân phối mô-đun

### Biến quyết định và dữ liệu đầu vào

Bộ chọn là một công cụ CLI Python chạy trong quy trình dựng bản release. Công cụ xuất tập mô-đun cài sẵn, bảng xếp hạng ứng viên, các ràng buộc khiến ứng viên bị loại và cấu hình đầu vào cho bước build. Ứng dụng dùng chính sách đã được đóng gói trong manifest. Với ba mô-đun có hai chế độ install-time hoặc on-demand, công cụ có tám cấu hình để đánh giá chính xác bằng liệt kê đầy đủ.

| Đầu vào | Nội dung |
| --- | --- |
| Danh mục thiết bị | Mã thiết bị thử, API, ABI, mật độ màn hình, locale và tệp cấu hình do bundletool xuất |
| Danh mục mô-đun | ID của ba mô-đun, tính năng cần có ngay khi ngoại tuyến và danh sách mô-đun cần cho mỗi bước nghiệp vụ |
| Bảng dung lượng | Byte tải ban đầu và byte tích lũy khi đã yêu cầu các tập mô-đun bổ sung, theo từng cấu hình và thiết bị |
| Kịch bản sử dụng | Chuỗi thao tác theo ca, thứ tự bước, mô-đun cần, trạng thái mạng và cờ cần hoạt động ngoại tuyến ngay |
| Ràng buộc | Ngân sách tải ban đầu tính bằng byte, tập mô-đun buộc cài sẵn và hồ sơ mạng dùng cho mô phỏng |

**Đơn vị mô phỏng** là hành trình bắt đầu sau một lượt cài mới, gồm một hoặc nhiều bước trong cùng ca. Mô-đun đã cài được tái sử dụng trong hành trình. Ví dụ, một người có thể mở tài liệu, chạy chẩn đoán, mở lại tài liệu rồi mới xuất PDF. Ca này chỉ phát sinh lượt tải tài liệu ở lần mở đầu nếu mô-đun chưa có.

### Sinh tám cấu hình và lấy dung lượng

1. Tạo bảng tám tổ hợp theo tập mô-đun cài sẵn. Một script sinh manifest của từng dynamic feature từ một mẫu duy nhất, đặt đúng một chế độ phân phối cho mỗi mô-đun. Script chạy trong vùng build riêng và lưu cấu hình đầu vào cạnh từng AAB.
2. Dựng AAB theo cùng cấu hình tối ưu mã và tài nguyên của bản D. Dùng cùng commit và dữ liệu. Giữ các mô-đun cài sẵn dưới dạng split riêng trong thí nghiệm bằng `dist:removable`, ghi thiết lập này trong báo cáo. bundletool có thể hợp nhất mô-đun install-time vào base theo thiết lập mặc định, nên cần kiểm tra danh sách split mà công cụ thực sự tạo. [Manifest Play Feature Delivery và quy tắc hợp nhất mô-đun](https://developer.android.com/guide/playcore/feature-delivery)
3. Dùng `bundletool get-device-spec` để chốt cấu hình Android 17. Tạo APK set bình thường từ từng AAB cho phép đo dung lượng. Lấy ước tính dung lượng tải ban đầu bằng `get-size total` với cùng device spec. Với tập mô-đun yêu cầu thêm, dùng `--modules` cho tập gồm base, các mô-đun cài sẵn và các mô-đun đã yêu cầu. Kiểm tra trường hợp tập bổ sung rỗng khớp số tải ban đầu và lưu cả giá trị min/max nếu công cụ trả một khoảng. Khóa một quy tắc dùng cùng trường số liệu cho mọi ứng viên, chẳng hạn dùng max nếu khoảng vẫn tồn tại. [Ước tính dung lượng theo thiết bị và tập mô-đun](https://developer.android.com/tools/bundletool#measure_size)
4. Tính dung lượng tải thêm bằng chênh lệch giữa hai trạng thái tích lũy của **cùng một APK set**. Nếu một bước cần hai mô-đun, thêm cả hai vào tập rồi lấy mức tăng một lần. Cách này tính theo tập split thực tế và phần phụ thuộc dùng chung. Lượt đo dung lượng dùng APK set bình thường. Tạo APK set có `--local-testing` riêng từ cùng AAB để diễn tập cài đặt.

Các lệnh chuẩn cho một cấu hình phân phối dùng tên artifact minh họa dưới đây. Script của nhóm truyền cùng thiết lập ký thử nghiệm vào hai lệnh `build-apks` và ghi phiên bản bundletool bên cạnh kết quả.

```text
adb shell getprop ro.build.version.release
adb shell getprop ro.build.version.sdk
java -jar bundletool.jar get-device-spec --output=android17.json
java -jar bundletool.jar build-apks --bundle=distribution.aab --output=distribution.apks
java -jar bundletool.jar get-size total --apks=distribution.apks --device-spec=android17.json
java -jar bundletool.jar build-apks --bundle=distribution.aab --output=distribution-local.apks --local-testing
java -jar bundletool.jar install-apks --apks=distribution-local.apks
```

### Cách chấm điểm và chọn

Với tập mô-đun cài sẵn `S`, đặt `B0(S)` là dung lượng tải ban đầu. Một cấu hình khả thi khi `B0(S) ≤ ngân sách` và `S` bao gồm các mô-đun bắt buộc sẵn sàng ngay ở đầu hành trình. Nếu một bước ngoại tuyến cần mô-đun chưa cài, chấm ca đó là **không hoàn tất** và ghi bước thất bại. Một cấu hình bỏ dở ca ngoại tuyến bắt buộc bị loại khỏi xếp hạng. Báo cáo các ca lỗi theo số lượt riêng và chỉ tính phân vị thời gian trên ca hoàn tất. Trên tập đánh giá, giữ nguyên cấu hình đã chọn và ghi các vi phạm phát sinh.

Với ca có mạng, ở mỗi bước công cụ xác định tập mô-đun còn thiếu. Thời gian chờ mô phỏng của bước được tính từ lượng byte tăng thêm và hồ sơ mạng đã chốt, cộng chi phí khởi tạo nếu bộ mô hình có số hiệu chỉnh phù hợp. Bản tối thiểu dùng `delta_bytes / goodput_bytes_per_second` cho phần truyền và ghi rõ phạm vi của mô hình. Khi mô phỏng một lần cài thành công, cập nhật tập đã cài trước khi xử lý bước tiếp theo. Cộng thời gian chờ của các bước thành **tổng thời gian chờ mô-đun trong một ca**.

Chọn cấu hình có **p95 tổng thời gian chờ mô phỏng thấp nhất** trên tập chọn cấu hình. Nếu bằng nhau, ưu tiên dung lượng tải ban đầu thấp hơn, rồi tổng dung lượng tải trung bình thấp hơn. Dùng thứ tự ID cố định làm tie-break cuối để cùng đầu vào luôn cho cùng kết quả. Đồng thời lưu các cấu hình không bị trội đồng thời về dung lượng tải ban đầu và p95 để vẽ đường đánh đổi khi thay đổi ngân sách. Với tập mô phỏng, định nghĩa p95 theo phần tử tại thứ hạng `ceil(0,95 × n)` sau khi sắp tăng dần.

```text
Đọc bảng dung lượng, hồ sơ mạng, ngân sách và các ca chọn cấu hình
Với từng tập mô-đun cài sẵn S trong tám cấu hình
    Bỏ qua ứng viên nếu vượt ngân sách hoặc thiếu mô-đun bắt buộc lúc cài
    Với từng ca
        Bắt đầu với tập mô-đun đã cài bằng S
        Với từng bước, xác định các mô-đun còn thiếu
        Nếu thiếu mô-đun ở một bước ngoại tuyến, ghi lỗi và kết thúc ca
        Nếu có mô-đun cần cài, tính byte tăng thêm và thời gian chờ
        Cập nhật tập đã cài sau mỗi lần cài thành công
    Đánh dấu ứng viên bất khả thi nếu có ca ngoại tuyến bắt buộc thất bại
    Lưu số ca hoàn tất, phân vị thời gian chờ và số byte
Chọn cấu hình khả thi theo thứ tự p95, byte ban đầu và byte trung bình
Chạy lại cấu hình đã chọn và các đối chứng trên tập ca đánh giá riêng
```

Nếu ngân sách thấp hơn cả gói cơ sở cộng phần bắt buộc hoặc mọi cấu hình đều vi phạm ca ngoại tuyến bắt buộc, trả về kết quả **không có cấu hình khả thi** kèm ràng buộc bị vi phạm. Thêm kiểm thử cho trường hợp này, trường hợp hai mô-đun được gọi trong một bước, một mô-đun được mở lặp lại, hai cấu hình bằng điểm và tập kịch bản rỗng.

### Ví dụ tính tay để kiểm tra bộ chọn

Dữ liệu dưới đây dùng để kiểm thử công thức. Giả sử base 12 MiB, tài liệu 3 MiB, chẩn đoán 4 MiB, PDF 6 MiB và giới hạn tải ban đầu 18 MiB. Trong 100 ca giả định có 80 ca chỉ mở tài liệu và 20 ca mở chẩn đoán rồi xuất PDF. Giả sử tốc độ truyền hữu dụng 1 MiB/giây, phần kích thước tăng cộng được trong bộ dữ liệu mẫu và bỏ qua thời gian khởi tạo trong ví dụ.

| Phương án | Tải ban đầu | Thời gian chờ của 80 ca tài liệu | Thời gian chờ của 20 ca chẩn đoán rồi PDF | p95 |
| --- | --- | --- | --- | --- |
| Cài sẵn tài liệu, theo tần suất mở | 15 MiB | 0 giây | 10 giây | 10 giây |
| Cài sẵn chẩn đoán | 16 MiB | 3 giây | 6 giây | 6 giây |
| Cài sẵn PDF | 18 MiB | 3 giây | 4 giây | 4 giây |

Trong ví dụ, cài sẵn PDF giảm p95 ở cùng mức trần 18 MiB và dùng nhiều hơn 3 MiB khi cài app so với phương án theo tần suất. Báo cáo cả hai con số để người đọc thấy chi phí của lựa chọn. Khi đo sản phẩm, dùng bảng dung lượng tính từ APK set theo thiết bị.

## 5. Kịch bản đo kiểm và phân tích

### Đối chứng và dữ liệu thực nghiệm

| Phương án đối chứng | Cách chọn | Vai trò |
| --- | --- | --- |
| Cài sẵn toàn bộ | Cài sẵn cả ba mô-đun | Mốc chi phí tải ban đầu và trạng thái sẵn sàng ngay |
| Theo nhu cầu toàn bộ | Cài base, yêu cầu mô-đun khi dùng | Mốc dung lượng tải ban đầu thấp nhất trong ma trận |
| Chọn theo tần suất | Cài các mô-đun bắt buộc trước. Xếp phần còn lại theo tỷ lệ ca có mở, thêm lần lượt nếu còn đủ ngân sách | Đối chứng trực tiếp với bộ chọn dưới cùng ràng buộc và cùng tập ca |
| Bộ chọn Nhóm 9 | Dùng thứ tự bước, kích thước tăng thêm và trạng thái mô-đun khi chấm cả hành trình | Phương án nghiên cứu |

Hai mốc toàn bộ vẫn xuất hiện trong bảng so sánh nếu vượt ngân sách hoặc vi phạm điều kiện ngoại tuyến. Đánh dấu trạng thái khả thi cạnh số đo. Nếu bộ chọn và đối chứng theo tần suất chọn cùng cấu hình, ghi kết quả trùng và dùng chung bản dựng để đo hành vi đó.

Tạo ba kiểu sử dụng gồm ca kiểm tra cơ bản, ca cần tra cứu/chẩn đoán và ca đi hết quy trình đến xuất PDF. Mỗi kiểu có nhiều mẫu thao tác và dữ liệu cụ thể. Chia theo **mẫu luồng**, lưu seed nếu sinh ca, và khóa tập chọn cấu hình trước khi dùng tập đánh giá. Mốc lập kế hoạch là ít nhất 100 ca mô phỏng cho mỗi tập, có đại diện của cả ba kiểu sử dụng. Chạy trên hai hồ sơ mạng mô phỏng và ba mức ngân sách, xác định mức ngân sách sau pilot dựa trên dung lượng thật của từng mô-đun. Dùng số lượng này cho thí nghiệm mô phỏng, còn đo thiết bị dùng lượt chạy độc lập theo giao thức bên dưới.

### Các ca đo trên Android 17

| Ca | Trạng thái và thao tác | Ghi nhận |
| --- | --- | --- |
| Cài sạch và dùng cơ bản | Cài mới bản đo, tắt kết nối nếu chạy ca offline, mở checklist và lưu ca | Base hoạt động, dung lượng tải ban đầu ước tính, ca hoàn tất |
| Mở mô-đun lần đầu | Xác nhận mô-đun chưa cài cho bản on-demand. Mở cùng tài liệu, chẩn đoán hoặc mẫu PDF ở mọi cấu hình | Chạm, gửi yêu cầu, cài xong, nội dung sẵn sàng và mã kết quả |
| Mở lại mô-đun | Dùng cùng dữ liệu sau khi xác nhận đã cài. Tách trạng thái cùng phiên và khởi động lại tiến trình | Thời gian từ chạm đến nội dung, số yêu cầu mới |
| Ca dùng nhiều mô-đun | Mở tài liệu, chẩn đoán, quay lại tài liệu rồi xuất PDF | Thời gian chờ từng bước, tổng thời gian chờ, tập mô-đun đã cài sau mỗi bước |
| Yêu cầu thất bại, thử lại | Tiêm lỗi cài trong chế độ thử nghiệm cục bộ, quay về checklist, sau đó thử lại | Mã lỗi, thông báo, checklist còn nguyên, tỷ lệ thử lại thành công |
| Chạm lặp hoặc quay về từ nền | Chạm mở hai lần rồi đưa app về nền trong lúc yêu cầu đang chạy. Mở app lại và tiếp tục | Số yêu cầu, trạng thái phục hồi, số lần điều hướng và ca có hoàn tất |

**Giao thức.** Khóa thiết bị hoặc AVD, OS, bản dựng, tệp dữ liệu và chuỗi thao tác. Dùng Android 17 thật khi có thiết bị cho phép đo hiệu năng đại diện. Gắn nhãn AVD cho lượt chạy trên máy ảo. Xác minh môi trường bằng hai thuộc tính `ro.build.version.release` và `ro.build.version.sdk`. Chạy các phương án xen kẽ để giảm sai lệch theo thời gian. Với lượt cài sạch, phục hồi snapshot sạch của AVD hoặc cài lại đúng quy trình trên thiết bị rồi kiểm tra trạng thái mô-đun. Với lượt mở lại, duy trì trạng thái đã cài và ghi rõ có khởi động lại tiến trình hay giữ cùng phiên. [Thiết lập thiết bị Android 17](https://developer.android.com/about/versions/17/get) · [Bối cảnh và giới hạn đo trên emulator](https://developer.android.com/topic/performance/benchmarking/macrobenchmark-overview)

**Cách ghi và tổng hợp.** Lấy mốc thời gian từ đồng hồ đơn điệu của thiết bị. Bắt đầu ở sự kiện chạm mở tính năng và kết thúc khi màn hình đã hiện nội dung của ca. Ghi riêng thời gian chờ yêu cầu cài mô-đun để đối chiếu với kết quả replay. Sau pilot, chốt 20 lượt thử cho mỗi tổ hợp chính của ca mở lần đầu và mở lại. Báo cáo trung vị và p90 trên các lượt hợp lệ, kèm số lượt thử, số lượt thành công và số lượt lỗi. Tính p90 theo thứ hạng ceil(0,90 × n). Nếu có lỗi, giữ lượt đó trong tỷ lệ thành công và ghi nguyên nhân. Khi số lượt hợp lệ quá ít, trình bày các giá trị quan sát bên cạnh phân vị. Dùng p95 cho tập mô phỏng lớn và giữ mẫu số theo từng tập.

**Phân loại nguồn số liệu.** Dung lượng tải theo thiết bị lấy từ bundletool và báo cáo là ước tính. Thời gian yêu cầu mô-đun trong `--local-testing` đo hành vi cài từ các APK tách đã chuyển vào thiết bị. Thời gian tải thực qua Google Play chỉ đi vào bảng đo mạng khi thực hiện được trên kênh kiểm thử nội bộ. Nếu dùng mô hình byte/tốc độ truyền để khảo sát mạng nhanh và chậm, ghi đúng là mô phỏng. [Kiểm thử cài mô-đun cục bộ](https://developer.android.com/guide/playcore/feature-delivery/on-demand#local-testing) · [Kênh kiểm thử nội bộ Google Play](https://support.google.com/googleplay/android-developer/answer/9845334)

Dữ liệu thô mỗi lượt gồm `run_id`, commit, hash artifact, cấu hình, thiết bị/OS, ca, trạng thái mô-đun, nguồn đo, các mốc thời gian, số yêu cầu và mã lỗi. Kết quả cần có bảng A/B/C/D theo thành phần APK, biểu đồ theo ngân sách về dung lượng tải ban đầu và p95 mô phỏng, cùng bảng đo Android 17 tách lượt mở lần đầu và mở lại. Khi phương án theo tần suất thắng hoặc hai phương án ngang nhau, giải thích bằng các ca chi phối kết quả.

## 6. Kịch bản demo và tiêu chí bàn giao

| Thời lượng | Thao tác | Bằng chứng hiện ra |
| --- | --- | --- |
| Khoảng 1 phút | Mở app trên Android 17, hiển thị API 37 và hoàn tất một checklist | App chạy đúng phiên bản và nghiệp vụ cơ sở hoạt động |
| Khoảng 2 phút | Mở hai APK trong APK Analyzer và bảng kết quả đầy đủ A/B/C/D | Số byte giảm ở từng bước, phần DEX và tài nguyên thay đổi, bộ kiểm thử chức năng đạt |
| Khoảng 2 phút | Chạy bộ chọn với cấu hình thiết bị đã chốt. Đổi ngân sách hoặc hồ sơ sử dụng rồi chạy lại | Tập mô-đun được chọn, lý do cấu hình bị loại, kết quả so với chọn theo tần suất |
| Khoảng 2 phút | Trình diễn một mô-đun cài sẵn và một mô-đun on-demand. Mở lần đầu, mở lại. Kích hoạt lỗi mô phỏng và thử lại | Trạng thái chờ, trạng thái đã cài, kết quả phục hồi và log theo từng thao tác |
| Khoảng 1 phút | Hiện biểu đồ đánh đổi và chốt điều kiện sử dụng | Dung lượng ban đầu, chờ lần đầu và trường hợp đối chứng cho kết quả tốt hơn nếu có |

Chuẩn bị sẵn các artifact đã dựng, tệp cấu hình thiết bị, nhật ký chạy và dữ liệu để mở lại biểu đồ. Kịch bản demo cục bộ dùng APK set đã triển khai đúng bằng bundletool. Xuất ảnh hoặc CSV cho bảng A/B/C/D để người xem có thể đối chiếu nhanh với artifact.

Bàn giao khi có đủ bốn APK release chạy đúng chức năng, các AAB phân phối và cấu hình sinh lại được, CLI chạy với bộ ca mẫu, log Android 17, dữ liệu đầu vào và script tổng hợp. Mỗi số liệu dùng trong báo cáo phải truy được về cấu hình, artifact và tập lần chạy tương ứng.

## 7. Lộ trình sáu tuần và phân công

Lịch tính tương đối từ lúc bắt đầu. Gắn người phụ trách cụ thể theo danh sách nhóm. Các nhánh dùng cùng hợp đồng dữ liệu, mốc sự kiện và bộ mẫu ngay từ đầu tuần 1.

| Đầu việc | Phụ trách | Đầu ra |
| --- | --- | --- |
| Ứng dụng và dữ liệu | Thành viên 1 | Base, Room, bộ ca bảo trì, dữ liệu cố định và hợp đồng cho ba tính năng |
| Kiến trúc mô-đun | Thành viên 2 | Ba dynamic feature, điều hướng, luồng cài và xử lý lỗi/thử lại |
| Build và phân tích gói | Thành viên 3 | Ma trận A/B/C/D, cấu hình release, script sinh AAB và bảng dung lượng theo thiết bị |
| Bộ chọn và thực nghiệm | Thành viên 4 | CLI, replay, đối chứng theo tần suất, kịch bản đo và script tổng hợp |
| Tích hợp và báo cáo | Cả nhóm | Kiểm thử chéo, Android 17, biểu đồ, báo cáo và demo bảo vệ |

| Tuần | Công việc và phụ thuộc | Mốc kiểm tra để chuyển bước |
| --- | --- | --- |
| **1** | Chốt RQ, cấu hình máy đo, hợp đồng dữ liệu, kịch bản mẫu và mốc giờ. Tạo ứng dụng khung và thử một mô-đun từ AAB | Base chạy trên Android 17. Một mô-đun thử nghiệm mở được bằng cơ chế cài cục bộ. Có một APK universal và một device spec xuất được |
| **2** | Triển khai luồng nghiệp vụ và ba mô-đun. Dựng môi trường test release. Viết bộ chọn chạy trên dữ liệu tính tay | Hoàn tất một ca từ checklist đến PDF. Bộ chọn trả đúng ví dụ, tình huống lặp mô-đun và trường hợp bất khả thi |
| **3** | Hoàn thiện A/B/C/D, luồng nhập JSON, bộ kiểm thử release và bảng byte APK. Kiểm tra mã/tài nguyên trong các split | Bốn APK có cùng bộ kiểm thử đạt. Kích thước truy xuất được. Cấu hình của D được khóa cho thí nghiệm phân phối |
| **4** | Sinh tám AAB phân phối, lấy bảng dung lượng, hiệu chỉnh workflow và chạy pilot trên Android 17 | Đủ bảng ứng viên theo device spec, đối chiếu đúng byte ban đầu, có baseline theo tần suất và dải ngân sách được chốt |
| **5** | Chạy replay trên tập đánh giá, chạy lặp các ca Android 17, xuất CSV và biểu đồ | Có bảng kết quả theo nguồn đo, số lượt hợp lệ và trường hợp lỗi. Một người khác có thể chạy lại kịch bản chính |
| **6** | Viết kết quả, thảo luận giới hạn, chỉnh kịch bản và diễn tập bảo vệ | Hoàn thành báo cáo 25–30 trang, chạy demo từ cài sạch đến thử lại và mở lại được dữ liệu/số đo nếu cần |

## 8. Bố cục báo cáo khoảng 28 trang

| Phần | Trang dự kiến | Nội dung |
| --- | ---: | --- |
| Mở đầu và phát biểu bài toán | 3 | Bối cảnh dung lượng phát hành, ba câu hỏi, ràng buộc Android 17 và phạm vi |
| Cơ sở kỹ thuật và khảo sát | 5 | APK/AAB, R8 và keep, split APK, Play Feature Delivery, đánh đổi giữa tải ban đầu và mở tính năng. Đối chiếu các cách đo và thiết kế đối chứng đã khảo sát |
| Thiết kế và triển khai | 6 | Kiến trúc app, ba mô-đun, vòng đời cài đặt, cách sinh bản dựng, công thức và thuật toán chọn |
| Phương pháp thực nghiệm | 5 | A/B/C/D, đối chứng phân phối, dữ liệu và tập ca, môi trường và cách định nghĩa các chỉ số |
| Kết quả và thảo luận | 7 | DEX/tài nguyên, đường đánh đổi theo ngân sách, độ trễ/lỗi trên Android 17, các trường hợp phương án đổi hoặc ngang nhau |
| Kết luận | 2 | Trả lời từng RQ, cấu hình khả thi và giới hạn của số đo |

Đưa lệnh build, tham số cấu hình, danh sách ca, đầu ra thô và hướng dẫn chạy lại vào phụ lục hoặc thư mục bàn giao kỹ thuật. Khi bảo vệ, tập trung vào hai kết luận có thể kiểm tra trực tiếp bằng artifact và log. Kết luận thứ nhất là mỗi can thiệp làm thay đổi phần nào của gói. Kết luận thứ hai là ràng buộc sử dụng nào quyết định mô-đun được cài sẵn.
