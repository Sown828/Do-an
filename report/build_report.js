/*
 * Build the graduation report (Vietnamese) as a .docx using docx-js.
 * Run:  node report/build_report.js
 * Output: report/BaoCao_DGA.docx
 */
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, HeadingLevel, AlignmentType,
  Table, TableRow, TableCell, WidthType, BorderStyle, ShadingType,
  ImageRun, PageNumber, Footer, PageBreak, LevelFormat,
  TabStopType, LeaderType, Tab, LineRuleType,
} = require("docx");

const AUTO = LineRuleType.AUTO;

// Optional page map for the static table of contents (two-pass render).
let TOC_PAGES = {};
try { if (process.env.TOC_PAGES) TOC_PAGES = JSON.parse(process.env.TOC_PAGES); } catch (e) {}

const FIG = path.join(__dirname, "..", "reports", "figures");

// ---- helpers -------------------------------------------------------------
function pngSize(file) {
  const b = fs.readFileSync(file);
  return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) };
}
function image(file, maxW = 560, caption = null) {
  const { w, h } = pngSize(file);
  const scale = Math.min(1, maxW / w);
  const children = [
    new ImageRun({
      type: "png",
      data: fs.readFileSync(file),
      transformation: { width: Math.round(w * scale), height: Math.round(h * scale) },
    }),
  ];
  const out = [new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 120, after: 60 }, children })];
  if (caption) {
    out.push(new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { after: 160 },
      children: [new TextRun({ text: caption, italics: true, size: 22 })],
    }));
  }
  return out;
}
function h1(text) { return new Paragraph({ heading: HeadingLevel.HEADING_1, spacing: { before: 320, after: 160 }, children: [new TextRun({ text })] }); }
function h2(text) { return new Paragraph({ heading: HeadingLevel.HEADING_2, spacing: { before: 240, after: 120 }, children: [new TextRun({ text })] }); }
function h3(text) { return new Paragraph({ heading: HeadingLevel.HEADING_3, spacing: { before: 200, after: 100 }, children: [new TextRun({ text })] }); }
function p(text, opts = {}) {
  return new Paragraph({
    alignment: AlignmentType.JUSTIFIED,
    spacing: { line: 360, lineRule: AUTO, after: 120 },
    children: [new TextRun({ text, ...opts })],
  });
}
// paragraph from an array of runs (for inline bold, etc.)
function pr(runs) {
  return new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { line: 360, lineRule: AUTO, after: 120 }, children: runs });
}
function bullet(text) {
  return new Paragraph({
    numbering: { reference: "bullets", level: 0 },
    alignment: AlignmentType.JUSTIFIED,
    spacing: { line: 340, lineRule: AUTO, after: 60 },
    children: [new TextRun({ text })],
  });
}
function numItem(text) {
  return new Paragraph({
    numbering: { reference: "numbers", level: 0 },
    alignment: AlignmentType.JUSTIFIED,
    spacing: { line: 340, lineRule: AUTO, after: 60 },
    children: [new TextRun({ text })],
  });
}
function caption(text) {
  return new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 160 }, children: [new TextRun({ text, italics: true, size: 22 })] });
}

// ---- table builder -------------------------------------------------------
const TOTAL_W = 8766; // DXA content width for A4 with ~1in margins (left 1700 for binding)
function table(headers, rows, widths) {
  const colW = widths || headers.map(() => Math.floor(TOTAL_W / headers.length));
  const border = { style: BorderStyle.SINGLE, size: 4, color: "999999" };
  const borders = { top: border, bottom: border, left: border, right: border };
  const headerRow = new TableRow({
    tableHeader: true,
    children: headers.map((htext, i) => new TableCell({
      width: { size: colW[i], type: WidthType.DXA },
      shading: { type: ShadingType.CLEAR, fill: "4c72b0" },
      margins: { top: 40, bottom: 40, left: 80, right: 80 },
      children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: htext, bold: true, color: "FFFFFF", size: 22 })] })],
    })),
  });
  const bodyRows = rows.map((r, ri) => new TableRow({
    children: r.map((cell, i) => new TableCell({
      width: { size: colW[i], type: WidthType.DXA },
      shading: ri % 2 ? { type: ShadingType.CLEAR, fill: "eef1f6" } : undefined,
      margins: { top: 30, bottom: 30, left: 80, right: 80 },
      children: [new Paragraph({ alignment: i === 0 ? AlignmentType.LEFT : AlignmentType.CENTER, children: [new TextRun({ text: String(cell), size: 22 })] })],
    })),
  }));
  return new Table({ columnWidths: colW, width: { size: TOTAL_W, type: WidthType.DXA }, borders, rows: [headerRow, ...bodyRows] });
}

// ---- title page ----------------------------------------------------------
function titleLine(text, opts = {}) {
  return new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 80 }, children: [new TextRun({ text, ...opts })] });
}

const titlePage = [
  titleLine("TRƯỜNG ĐẠI HỌC .............................", { bold: true, size: 26 }),
  titleLine("KHOA CÔNG NGHỆ THÔNG TIN", { bold: true, size: 26 }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 480 }, children: [new TextRun({ text: "──────────", size: 24 })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 240, after: 120 }, children: [new TextRun({ text: "ĐỒ ÁN TỐT NGHIỆP", bold: true, size: 32 })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 240, after: 480 }, children: [new TextRun({ text: "NGHIÊN CỨU PHÁT HIỆN VÀ PHÂN LOẠI TÊN MIỀN DGA SỬ DỤNG HỌC SÂU", bold: true, size: 30, color: "1F3864" })] }),
  titleLine("Giảng viên hướng dẫn:  .............................", { size: 26 }),
  titleLine("Sinh viên thực hiện:      .............................", { size: 26 }),
  titleLine("Mã số sinh viên:           .............................", { size: 26 }),
  titleLine("Lớp / Khóa:                  .............................", { size: 26 }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 720 }, children: [new TextRun({ text: "Năm 2026", bold: true, size: 26 })] }),
  new Paragraph({ children: [new PageBreak()] }),
];

// ---- table of contents (static, two-pass) --------------------------------
const TOC_ENTRIES = [
  ["LỜI CẢM ƠN", 1],
  ["TÓM TẮT", 1],
  ["CHƯƠNG 1. GIỚI THIỆU", 1],
  ["1.1. Đặt vấn đề", 2],
  ["1.2. Mục tiêu và phạm vi", 2],
  ["1.3. Đóng góp của đồ án", 2],
  ["1.4. Bố cục đồ án", 2],
  ["CHƯƠNG 2. CƠ SỞ LÝ THUYẾT", 1],
  ["2.1. Hệ thống tên miền DNS", 2],
  ["2.2. Botnet và hạ tầng điều khiển C&C", 2],
  ["2.3. Thuật toán sinh tên miền (DGA)", 2],
  ["2.4. Các hướng phát hiện DGA", 2],
  ["2.5. Học sâu cho dữ liệu chuỗi ký tự", 2],
  ["CHƯƠNG 3. CÁC NGHIÊN CỨU LIÊN QUAN", 1],
  ["CHƯƠNG 4. PHƯƠNG PHÁP ĐỀ XUẤT", 1],
  ["4.1. Tổng quan hệ thống", 2],
  ["4.2. Xây dựng tập dữ liệu", 2],
  ["4.3. Tiền xử lý và biểu diễn ký tự", 2],
  ["4.4. Kiến trúc mô hình", 2],
  ["4.5. Huấn luyện", 2],
  ["CHƯƠNG 5. THỰC NGHIỆM VÀ ĐÁNH GIÁ", 1],
  ["5.1. Môi trường và cấu hình", 2],
  ["5.2. Độ đo đánh giá", 2],
  ["5.3. Kết quả bài toán phát hiện", 2],
  ["5.4. Kết quả bài toán phân loại họ", 2],
  ["5.5. Phân tích theo từng họ", 2],
  ["5.6. Thảo luận và phân tích lỗi", 2],
  ["CHƯƠNG 6. KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN", 1],
  ["6.1. Kết luận", 2],
  ["6.2. Hướng phát triển", 2],
  ["TÀI LIỆU THAM KHẢO", 1],
];

function tocParagraphs() {
  return TOC_ENTRIES.map(([title, level]) => {
    const page = TOC_PAGES[title] != null ? String(TOC_PAGES[title]) : "";
    return new Paragraph({
      spacing: { after: level === 1 ? 90 : 60, line: 300, lineRule: AUTO },
      indent: level === 2 ? { left: 360 } : undefined,
      tabStops: [{ type: TabStopType.RIGHT, position: TOTAL_W, leader: LeaderType.DOT }],
      children: [
        new TextRun({ text: title, bold: level === 1, size: 24 }),
        new TextRun({ children: [new Tab()], size: 24 }),
        new TextRun({ text: page, size: 24 }),
      ],
    });
  });
}

// ---- front matter --------------------------------------------------------
const frontMatter = [
  h1("LỜI CẢM ƠN"),
  p("Em xin gửi lời cảm ơn chân thành tới thầy/cô giáo hướng dẫn đã tận tình định hướng và góp ý trong suốt quá trình thực hiện đồ án. Em cũng xin cảm ơn quý thầy cô trong Khoa Công nghệ thông tin đã trang bị cho em nền tảng kiến thức vững chắc, cùng gia đình và bạn bè đã luôn động viên, hỗ trợ để em hoàn thành đồ án tốt nghiệp này."),
  new Paragraph({ children: [new PageBreak()] }),

  h1("TÓM TẮT"),
  p("Thuật toán sinh tên miền (Domain Generation Algorithm - DGA) là kỹ thuật được nhiều dòng mã độc và botnet sử dụng để tạo ra một số lượng lớn tên miền giả nhằm duy trì kênh liên lạc với máy chủ điều khiển (C&C), qua đó né tránh các cơ chế phòng thủ dựa trên danh sách đen. Đồ án này nghiên cứu và xây dựng một hệ thống học sâu ở mức ký tự để (i) phát hiện tên miền DGA (bài toán phân loại nhị phân) và (ii) phân loại tên miền DGA theo họ mã độc (bài toán phân loại đa lớp gồm benign và 15 họ DGA)."),
  p("Chúng tôi tự xây dựng một tập dữ liệu gồm 25.000 tên miền lành tính (trích từ danh sách 100.000 tên miền phổ biến nhất) và 30.000 tên miền DGA sinh từ 15 họ khác nhau, bao gồm cả nhóm sinh theo số học (arithmetic-based) và nhóm ghép từ điển (dictionary-based). Ba kiến trúc học sâu được khảo sát: CharCNN, BiLSTM và mô hình lai CNN-BiLSTM, so sánh với baseline học máy cổ điển Random Forest trên đặc trưng thủ công."),
  pr([
    new TextRun("Kết quả cho thấy mô hình lai CNN-BiLSTM đạt "),
    new TextRun({ text: "độ chính xác 94,0% và ROC-AUC 0,9875", bold: true }),
    new TextRun(" ở bài toán phát hiện; mô hình BiLSTM đạt "),
    new TextRun({ text: "độ chính xác 72,6% và macro-F1 0,649", bold: true }),
    new TextRun(" ở bài toán phân loại họ. Các mô hình học sâu vượt trội baseline Random Forest, đặc biệt ở khả năng cân bằng giữa các lớp. Phân tích lỗi chỉ ra rằng việc phân loại họ khó hơn nhiều so với phát hiện, do một nhóm họ sinh chuỗi \"ngẫu nhiên đồng nhất\" có phân phối ký tự gần như không thể phân biệt, và do các họ ghép từ điển dễ bị nhầm với tên miền lành tính."),
  ]),
  new Paragraph({ children: [new PageBreak()] }),

  new Paragraph({ spacing: { after: 160 }, children: [new TextRun({ text: "MỤC LỤC", bold: true, size: 32, color: "1F3864" })] }),
  ...tocParagraphs(),
  new Paragraph({ children: [new PageBreak()] }),
];

// ---- body ----------------------------------------------------------------
const body = [
  // ======================= CHƯƠNG 1 =======================
  h1("CHƯƠNG 1. GIỚI THIỆU"),
  h2("1.1. Đặt vấn đề"),
  p("Trong một cuộc tấn công bằng botnet, hàng nghìn máy tính bị lây nhiễm (bot) cần liên lạc với máy chủ điều khiển và ra lệnh (Command-and-Control, viết tắt C&C) để nhận lệnh, tải thêm mã độc hoặc gửi dữ liệu đánh cắp. Nếu địa chỉ máy chủ C&C được \"nhúng cứng\" trong mã độc, người phòng thủ chỉ cần phát hiện và chặn địa chỉ đó là toàn bộ botnet bị vô hiệu hoá. Để chống lại điều này, kẻ tấn công sử dụng thuật toán sinh tên miền (DGA): cả mã độc lẫn máy chủ cùng chạy một thuật toán tất định, dựa trên một hạt giống (seed) và thường là ngày hiện tại, để sinh ra hàng trăm đến hàng nghìn tên miền \"ứng viên\" mỗi ngày."),
  p("Bot sẽ lần lượt truy vấn DNS các tên miền này cho tới khi tìm được tên miền mà kẻ tấn công đã thực sự đăng ký, và kết nối tới đó. Người phòng thủ không biết trước tên miền nào sẽ được đăng ký, nên không thể chặn hết bằng danh sách đen tĩnh. Kỹ thuật này khiến việc gỡ bỏ (takedown) hạ tầng botnet trở nên khó khăn và tốn kém. Nhiều họ mã độc nổi tiếng như Conficker, Zeus/Gameover, Necurs, Qakbot hay Ramnit đều sử dụng DGA."),
  p("Điểm mấu chốt là các tên miền do DGA sinh ra thường có đặc điểm ngôn ngữ bất thường: chuỗi ký tự trông ngẫu nhiên (ví dụ \"kwtoestnessbiophysicalohax\", \"1q2w3e4r5t6y\") với entropy cao, hoặc được ghép máy móc từ các từ trong từ điển (\"smichbrief\", \"knivedawfullerdivinely\"). Con người dễ nhận ra sự khác biệt so với các tên miền do người đăng ký (google, facebook, vnexpress). Đây chính là bài toán rất phù hợp với các mô hình học sâu ở mức ký tự, vốn có khả năng tự học các đặc trưng hình thái của chuỗi mà không cần thiết kế đặc trưng thủ công."),
  h2("1.2. Mục tiêu và phạm vi"),
  p("Mục tiêu của đồ án là nghiên cứu, xây dựng và đánh giá một hệ thống học sâu hoàn chỉnh cho hai bài toán liên quan tới DGA:"),
  numItem("Phát hiện (detection): phân loại nhị phân một tên miền là lành tính (benign) hay do DGA sinh ra."),
  numItem("Phân loại họ (family classification): với tên miền DGA, xác định nó thuộc họ mã độc nào — bài toán đa lớp gồm lớp benign và 15 họ DGA."),
  p("Phạm vi của đồ án bao gồm: (i) xây dựng tập dữ liệu có nhãn từ nguồn tên miền lành tính công khai và bộ sinh DGA tự cài đặt; (ii) thiết kế và huấn luyện ba kiến trúc học sâu tiêu biểu (CNN, LSTM, và mô hình lai); (iii) so sánh với một baseline học máy cổ điển; và (iv) phân tích, đánh giá kết quả một cách định lượng lẫn định tính. Đồ án tập trung vào phân tích tên miền độc lập (per-domain, lexical), không sử dụng thông tin ngữ cảnh mạng như lưu lượng DNS, WHOIS hay đồ thị truy vấn."),
  h2("1.3. Đóng góp của đồ án"),
  bullet("Cài đặt lại (clean-room) 15 bộ sinh DGA thuộc hai nhóm số học và từ điển, cho phép tạo tập dữ liệu có nhãn theo họ một cách tất định, tái lập được và hoàn toàn ngoại tuyến."),
  bullet("Thiết kế pipeline xử lý ở mức nhãn cấp hai (SLD) nhằm loại bỏ khả năng mô hình \"gian lận\" dựa vào phần đuôi tên miền (TLD), buộc mô hình phải học đặc trưng sinh chuỗi thực sự."),
  bullet("Cài đặt và so sánh ba kiến trúc học sâu (CharCNN, BiLSTM, CNN-BiLSTM) cùng baseline Random Forest cho cả hai bài toán, với bộ độ đo đầy đủ."),
  bullet("Phân tích lỗi chuyên sâu, chỉ ra vì sao phân loại họ khó hơn phát hiện và những họ nào về bản chất là khó phân biệt."),
  h2("1.4. Bố cục đồ án"),
  p("Phần còn lại của đồ án được tổ chức như sau. Chương 2 trình bày cơ sở lý thuyết về DNS, botnet, DGA và học sâu cho dữ liệu chuỗi. Chương 3 khảo sát các nghiên cứu liên quan. Chương 4 mô tả phương pháp đề xuất: xây dựng dữ liệu, biểu diễn đặc trưng và các kiến trúc mô hình. Chương 5 trình bày thực nghiệm, kết quả và phân tích. Chương 6 kết luận và nêu hướng phát triển."),

  // ======================= CHƯƠNG 2 =======================
  h1("CHƯƠNG 2. CƠ SỞ LÝ THUYẾT"),
  h2("2.1. Hệ thống tên miền DNS"),
  p("Hệ thống tên miền (Domain Name System - DNS) là \"danh bạ\" của Internet, ánh xạ các tên miền dễ nhớ (ví dụ example.com) sang địa chỉ IP mà máy tính sử dụng để định tuyến. Một tên miền đầy đủ (FQDN) được cấu trúc phân cấp từ phải sang trái: tên miền cấp cao nhất (Top-Level Domain - TLD, ví dụ .com, .net, .vn), tên miền cấp hai (Second-Level Domain - SLD, ví dụ \"example\"), và có thể có các tên miền con (subdomain)."),
  p("Trong bài toán DGA, phần được thuật toán sinh ra thường chính là nhãn SLD, còn TLD được chọn từ một tập cố định. Vì vậy, đặc trưng phân biệt quan trọng nhất nằm ở nhãn SLD. Đây là lý do đồ án chuẩn hoá mọi tên miền về nhãn SLD trước khi đưa vào mô hình (xem mục 4.2)."),
  h2("2.2. Botnet và hạ tầng điều khiển C&C"),
  p("Botnet là mạng lưới các thiết bị bị chiếm quyền điều khiển bởi kẻ tấn công (botmaster) thông qua kênh C&C. Kênh C&C có thể tập trung (mọi bot kết nối tới một vài máy chủ) hoặc phi tập trung (P2P). DGA là kỹ thuật giúp kênh C&C tập trung trở nên linh hoạt (agile): thay vì một địa chỉ cố định, botmaster chỉ cần đăng ký trước một trong hàng nghìn tên miền mà thuật toán sẽ sinh ra trong ngày. Nhờ đó, ngay cả khi một tên miền C&C bị chặn, bot vẫn có thể tìm thấy máy chủ qua tên miền khác trong danh sách."),
  h2("2.3. Thuật toán sinh tên miền (DGA)"),
  p("Về bản chất, một DGA là một hàm tất định f(seed, thời điểm) → tập tên miền. Cùng một seed và cùng thời điểm sẽ cho ra cùng một tập tên miền ở cả phía mã độc lẫn phía botmaster. Có thể phân loại DGA theo cách sinh nhãn như sau:"),
  h3("2.3.1. DGA dựa trên số học / băm (arithmetic / hash-based)"),
  p("Nhóm này sử dụng các bộ sinh số giả ngẫu nhiên (PRNG) như bộ sinh đồng dư tuyến tính (LCG), Mersenne-Twister, hoặc hàm băm (MD5, SHA-1) để tạo ra chuỗi ký tự trông ngẫu nhiên. Ví dụ: Cryptolocker, Ramnit, Necurs, Qakbot, Murofet dùng biến thể LCG/băm; Chinad dùng SHA-1. Các tên miền tạo ra có entropy cao và hiếm khi chứa n-gram \"giống ngôn ngữ tự nhiên\"."),
  h3("2.3.2. DGA dựa trên từ điển (wordlist / dictionary-based)"),
  p("Nhóm này ghép nối các từ lấy từ một từ điển được nhúng trong mã độc, tạo ra tên miền trông \"giống ngôn ngữ\" hơn (ví dụ Suppobox, Matsnu, Gozi). Vì các nhãn này có entropy thấp và chứa nhiều n-gram hợp lệ, chúng khó bị phát hiện hơn nhiều bằng các phương pháp dựa trên entropy, và dễ bị nhầm với tên miền lành tính."),
  p("Sự tồn tại song song của hai nhóm này là lý do chính khiến bài toán trở nên thú vị: một hệ thống tốt phải vừa bắt được các chuỗi \"ngẫu nhiên\" vừa nhận ra các tổ hợp từ bất thường."),
  h2("2.4. Các hướng phát hiện DGA"),
  bullet("Danh sách đen (blacklist): đơn giản nhưng bất lực trước tên miền mới sinh mỗi ngày."),
  bullet("Phân tích thống kê không giám sát: gom cụm truy vấn DNS thất bại (NXDomain) theo hành vi (ví dụ hệ thống Pleiades, Phoenix). Hiệu quả ở mức mạng nhưng cần dữ liệu ngữ cảnh."),
  bullet("Học máy cổ điển với đặc trưng thủ công: độ dài, entropy Shannon, tỉ lệ nguyên âm/phụ âm/chữ số, tần suất n-gram... đưa vào Random Forest, SVM, v.v. Phụ thuộc nhiều vào chất lượng đặc trưng."),
  bullet("Học sâu ở mức ký tự: mô hình tự học biểu diễn từ chuỗi ký tự thô, đạt hiệu năng cao mà không cần thiết kế đặc trưng. Đây là hướng tiếp cận của đồ án."),
  h2("2.5. Học sâu cho dữ liệu chuỗi ký tự"),
  h3("2.5.1. Lớp nhúng (embedding)"),
  p("Mỗi ký tự được ánh xạ thành một vector số thực có thể học được (embedding). Nhờ đó mô hình biểu diễn được sự \"gần gũi\" giữa các ký tự theo vai trò của chúng trong dữ liệu, thay vì mã hoá one-hot rời rạc."),
  h3("2.5.2. Mạng tích chập 1 chiều (CNN 1D)"),
  p("Một bộ lọc tích chập trượt trên chuỗi embedding hoạt động như một bộ dò n-gram: nó học nhận diện các mẫu ký tự cục bộ (2-, 3-, 4-gram...) đặc trưng. Nhiều bộ lọc với các kích thước cửa sổ khác nhau, kết hợp phép gộp cực đại toàn cục (global max-pooling), cho phép mô hình phát hiện các n-gram bất thường ở bất kỳ vị trí nào trong tên miền."),
  h3("2.5.3. Mạng hồi tiếp và LSTM/BiLSTM"),
  p("Mạng hồi tiếp (RNN) xử lý chuỗi tuần tự, nhưng gặp vấn đề triệt tiêu gradient với chuỗi dài. LSTM (Long Short-Term Memory) khắc phục điều này nhờ cơ chế cổng (gate) và ô nhớ, cho phép ghi nhớ phụ thuộc xa. BiLSTM chạy đồng thời hai chiều (trái→phải và phải→trái), giúp mỗi vị trí nắm được ngữ cảnh cả hai phía — rất hữu ích để mô hình hoá quy luật sinh chuỗi của DGA."),
  h3("2.5.4. Hàm mất mát và tối ưu"),
  p("Cả hai bài toán được huấn luyện với hàm mất mát Cross-Entropy. Với bài toán đa lớp mất cân bằng, ta thêm trọng số lớp (class weight) tỉ lệ nghịch với tần suất lớp để tránh mô hình thiên vị lớp đông. Thuật toán tối ưu Adam được dùng nhờ tốc độ hội tụ tốt và ít nhạy với việc chọn learning rate; kỹ thuật dừng sớm (early stopping) theo mất mát trên tập kiểm định giúp tránh quá khớp."),

  // ======================= CHƯƠNG 3 =======================
  h1("CHƯƠNG 3. CÁC NGHIÊN CỨU LIÊN QUAN"),
  p("Antonakakis và cộng sự [5] là một trong những công trình sớm đặt nền móng cho phát hiện DGA ở mức mạng với hệ thống Pleiades, khai thác các truy vấn NXDomain. Schiavoni và cộng sự [4] đề xuất Phoenix kết hợp đặc trưng ngôn ngữ và IP để theo dõi botnet DGA."),
  p("Woodbridge và cộng sự [1] là công trình tiên phong áp dụng LSTM ở mức ký tự để phát hiện DGA theo từng tên miền, không cần đặc trưng thủ công hay ngữ cảnh, đạt hiệu năng vượt trội các phương pháp trước đó và có thể phân loại đa họ. Anderson và cộng sự [2] (DeepDGA) sử dụng mạng đối sinh để tạo tên miền DGA khó phát hiện và dùng chính chúng để tăng cường bộ phát hiện. Yu và cộng sự [3] so sánh CNN và RNN ở mức ký tự, cho thấy CNN đạt hiệu năng cạnh tranh với chi phí huấn luyện thấp hơn."),
  p("Đối với DGA từ điển — nhóm khó nhất — Sivaguru và cộng sự [8] (Bilbo) đề xuất mô hình lai để phát hiện lưu lượng DGA từ điển theo thời gian thực. Tran và cộng sự [9] (LSTM.MI) tập trung vào vấn đề mất cân bằng đa lớp trong phát hiện botnet DGA, đề xuất hàm mất mát nhạy chi phí — rất liên quan tới bài toán phân loại họ trong đồ án này. Plohmann và cộng sự [6] xây dựng DGArchive, một kho dữ liệu DGA quy mô lớn; còn Johannes Bader [7] công bố các phân tích dịch ngược thuật toán DGA mà đồ án tham khảo để cài đặt lại bộ sinh."),
  p("So với các công trình trên, đồ án này không nhằm tạo ra kỹ thuật mới mà tổng hợp và tái hiện một cách bài bản: xây dựng lại dữ liệu tất định, so sánh song song ba kiến trúc và baseline, đồng thời phân tích kỹ hiện tượng nhầm lẫn giữa các họ — điều thường bị bỏ qua khi chỉ báo cáo độ chính xác tổng thể."),

  // ======================= CHƯƠNG 4 =======================
  h1("CHƯƠNG 4. PHƯƠNG PHÁP ĐỀ XUẤT"),
  h2("4.1. Tổng quan hệ thống"),
  p("Hệ thống gồm bốn khối nối tiếp: (1) Xây dựng dữ liệu — sinh tên miền DGA theo họ và thu thập tên miền lành tính; (2) Tiền xử lý — trích nhãn SLD và mã hoá ký tự thành vector số; (3) Mô hình học sâu — CharCNN / BiLSTM / CNN-BiLSTM cho hai bài toán; (4) Đánh giá — tính các độ đo, vẽ ma trận nhầm lẫn và đường cong ROC. Toàn bộ pipeline được thiết kế tất định (cố định seed) để tái lập kết quả."),
  h2("4.2. Xây dựng tập dữ liệu"),
  h3("4.2.1. Tên miền lành tính (benign)"),
  p("Tên miền lành tính được lấy từ danh sách 100.000 tên miền phổ biến nhất (mirror công khai của bộ xếp hạng lưu lượng). Mỗi tên miền được rút gọn về nhãn SLD (ví dụ google.com → \"google\", bbc.co.uk → \"bbc\"), loại trùng lặp và giới hạn độ dài hợp lệ. Đồ án sử dụng 25.000 nhãn SLD lành tính."),
  h3("4.2.2. Tên miền DGA"),
  p("Đồ án cài đặt lại 15 bộ sinh DGA dựa trên các phân tích dịch ngược công khai [7], phục vụ mục đích nghiên cứu phòng thủ. 15 họ gồm hai nhóm:"),
  bullet("Nhóm số học/băm (12 họ): banjori, chinad, corebot, dircrypt, murofet, necurs, proslikefan, qakbot, ramdo, ranbyus, simda, tinba."),
  bullet("Nhóm từ điển (3 họ): gozi, matsnu, suppobox."),
  p("Mỗi họ sinh 2.000 nhãn duy nhất (tổng 30.000 nhãn DGA). Việc sinh là tất định theo seed, đảm bảo tái lập."),
  h3("4.2.3. Chuẩn hoá về nhãn SLD và chống rò rỉ TLD"),
  p("Một cạm bẫy phổ biến là để mô hình học theo phần TLD: nếu một họ luôn dùng một TLD đặc thù (ví dụ .ddns.net), mô hình có thể \"đoán\" họ chỉ nhờ TLD mà không thực sự học quy luật sinh chuỗi. Để tránh điều này, đồ án chỉ giữ lại nhãn SLD do thuật toán sinh ra và bỏ hoàn toàn TLD ở cả tên miền benign lẫn DGA. Nhờ vậy, cả bài toán phát hiện lẫn phân loại đều buộc phải dựa trên đặc trưng hình thái của chính nhãn sinh ra."),
  h3("4.2.4. Chia tập dữ liệu"),
  p("Tổng cộng 55.000 mẫu được chia theo tỉ lệ 70% huấn luyện / 15% kiểm định / 15% kiểm tra, phân tầng (stratified) theo họ để mọi lớp đều xuất hiện đủ trong từng tập. Kết quả: 38.500 mẫu huấn luyện, 8.250 kiểm định và 8.250 kiểm tra."),
  ...image(path.join(FIG, "class_distribution.png"), 460, "Hình 4.1. Phân bố số lượng mẫu theo lớp (benign và 15 họ DGA)."),
  h2("4.3. Tiền xử lý và biểu diễn ký tự"),
  p("Bộ từ vựng ký tự gồm 26 chữ cái thường, 10 chữ số và dấu gạch nối, cùng hai token đặc biệt <pad> (chỉ số 0, dùng để đệm) và <unk> (ký tự ngoài từ vựng) — tổng cộng 39 token. Mỗi nhãn SLD được viết thường, cắt/đệm về độ dài cố định 40 ký tự và mã hoá thành một vector số nguyên. Độ dài 40 đủ bao phủ hầu hết các nhãn (kể cả banjori dài 26 ký tự) trong khi giữ chi phí tính toán thấp."),
  ...image(path.join(FIG, "length_distribution.png"), 460, "Hình 4.2. Phân bố độ dài nhãn SLD: benign so với DGA."),
  ...image(path.join(FIG, "entropy_distribution.png"), 460, "Hình 4.3. Phân bố entropy Shannon: benign (thấp hơn) so với DGA (cao hơn), với vùng chồng lấn ứng với các họ từ điển."),
  h2("4.4. Kiến trúc mô hình"),
  h3("4.4.1. CharCNN"),
  p("Chuỗi ký tự sau khi nhúng (embedding 64 chiều) được đưa qua bốn bộ tích chập 1 chiều song song với kích thước cửa sổ 2, 3, 4, 5 (mỗi loại 128 bộ lọc), đóng vai trò các bộ dò n-gram. Đầu ra mỗi nhánh được gộp cực đại toàn cục, nối lại, qua dropout và một lớp fully-connected để cho ra logit. Ưu điểm: nhanh, nắm bắt tốt các mẫu ký tự cục bộ."),
  h3("4.4.2. BiLSTM"),
  p("Chuỗi embedding được đưa qua một lớp LSTM hai chiều (hidden 128 mỗi chiều). Biểu diễn của chuỗi được lấy bằng cách trung bình có mặt nạ (bỏ qua vị trí đệm) trên toàn bộ chuỗi trạng thái ẩn, rồi qua dropout và lớp fully-connected. Ưu điểm: mô hình hoá tốt quy luật tuần tự và phụ thuộc xa."),
  h3("4.4.3. CNN-BiLSTM (mô hình lai)"),
  p("Chuỗi embedding trước tiên qua một lớp tích chập 1 chiều để trích đặc trưng n-gram cục bộ, sau đó chuỗi đặc trưng này được đưa vào BiLSTM để mô hình hoá phụ thuộc dài, cuối cùng gộp cực đại và phân lớp. Mô hình kết hợp thế mạnh của cả hai kiến trúc và, như sẽ thấy ở Chương 5, cho kết quả phát hiện tốt nhất."),
  h2("4.5. Huấn luyện"),
  p("Cả hai bài toán dùng Cross-Entropy; riêng bài toán đa lớp bổ sung trọng số lớp để giảm thiên vị. Thuật toán tối ưu là Adam với learning rate 1e-3, kích thước batch 256. Huấn luyện tối đa 15 epoch (phát hiện) và 20 epoch (phân loại), dừng sớm khi mất mát kiểm định không cải thiện sau 4 epoch, và lưu lại trọng số tại epoch tốt nhất."),

  // ======================= CHƯƠNG 5 =======================
  h1("CHƯƠNG 5. THỰC NGHIỆM VÀ ĐÁNH GIÁ"),
  h2("5.1. Môi trường và cấu hình"),
  p("Toàn bộ thực nghiệm chạy trên CPU (4 nhân) với PyTorch. Việc chỉ dùng CPU cho thấy phương pháp khả thi ngay cả khi không có GPU, nhờ mô hình gọn nhẹ và chuỗi đầu vào ngắn. Các seed ngẫu nhiên được cố định để đảm bảo tái lập."),
  h2("5.2. Độ đo đánh giá"),
  p("Bài toán phát hiện (nhị phân) dùng: Accuracy, Precision, Recall, F1 và ROC-AUC. Bài toán phân loại họ (đa lớp) dùng: Accuracy, macro-Precision/Recall/F1 (trung bình đều theo lớp, phản ánh công bằng giữa lớp lớn và lớp nhỏ) và weighted-F1."),
  h2("5.3. Kết quả bài toán phát hiện"),
  p("Bảng 5.1 tổng hợp kết quả trên tập kiểm tra. Cả ba mô hình học sâu đều vượt baseline Random Forest; mô hình lai CNN-BiLSTM đạt kết quả tốt nhất với Accuracy 0,9400, F1 0,9440 và ROC-AUC 0,9875."),
  caption("Bảng 5.1. Kết quả bài toán phát hiện (benign vs DGA) trên tập kiểm tra."),
  table(
    ["Mô hình", "Accuracy", "Precision", "Recall", "F1", "ROC-AUC"],
    [
      ["CharCNN", "0.9375", "0.9630", "0.9207", "0.9414", "0.9860"],
      ["BiLSTM", "0.9327", "0.9460", "0.9298", "0.9378", "0.9840"],
      ["CNN-BiLSTM", "0.9400", "0.9615", "0.9271", "0.9440", "0.9875"],
      ["Random Forest", "0.8657", "0.8818", "0.8704", "0.8761", "0.9444"],
    ],
    [2200, 1320, 1320, 1320, 1300, 1306]
  ),
  ...image(path.join(FIG, "binary_roc.png"), 420, "Hình 5.1. Đường cong ROC của mô hình CNN-BiLSTM (AUC = 0,9875)."),
  ...image(path.join(FIG, "binary_history.png"), 520, "Hình 5.2. Diễn biến mất mát và độ chính xác theo epoch (CNN-BiLSTM, phát hiện)."),
  ...image(path.join(FIG, "binary_confusion.png"), 380, "Hình 5.3. Ma trận nhầm lẫn bài toán phát hiện (chuẩn hoá theo hàng)."),
  p("ROC-AUC gần 0,99 cho thấy khả năng phân tách benign/DGA rất tốt. Phần lớn lỗi còn lại (recall 0,927) đến từ các họ DGA từ điển có nhãn trông giống tên miền lành tính, sẽ được phân tích ở mục 5.6."),
  h2("5.4. Kết quả bài toán phân loại họ"),
  p("Bảng 5.2 cho thấy BiLSTM đạt kết quả tốt nhất (Accuracy 0,7255; macro-F1 0,6490). Điều đáng chú ý là dù Random Forest có Accuracy khá gần (0,7002), macro-F1 của nó thấp hơn hẳn (0,5468), nghĩa là các mô hình học sâu cân bằng hơn giữa các lớp — một ưu điểm quan trọng trong bối cảnh mất cân bằng."),
  caption("Bảng 5.2. Kết quả bài toán phân loại họ (benign + 15 họ DGA) trên tập kiểm tra."),
  table(
    ["Mô hình", "Accuracy", "Macro-P", "Macro-R", "Macro-F1", "Weighted-F1"],
    [
      ["CharCNN", "0.6658", "0.5795", "0.6416", "0.5859", "0.6819"],
      ["BiLSTM", "0.7255", "0.6390", "0.6910", "0.6490", "0.7390"],
      ["CNN-BiLSTM", "0.7206", "0.6346", "0.6959", "0.6418", "0.7301"],
      ["Random Forest", "0.7002", "0.5593", "0.5442", "0.5468", "0.6745"],
    ],
    [2200, 1320, 1300, 1300, 1320, 1326]
  ),
  ...image(path.join(FIG, "multiclass_history.png"), 520, "Hình 5.4. Diễn biến huấn luyện của BiLSTM (phân loại họ)."),
  ...image(path.join(FIG, "multiclass_confusion.png"), 540, "Hình 5.5. Ma trận nhầm lẫn 16 lớp của BiLSTM (chuẩn hoá theo hàng)."),
  h2("5.5. Phân tích theo từng họ"),
  p("Bảng 5.3 trình bày F1 theo lớp của mô hình BiLSTM. Có thể chia các họ thành ba nhóm rõ rệt."),
  caption("Bảng 5.3. F1 theo lớp (BiLSTM, phân loại họ)."),
  table(
    ["Lớp", "F1", "Nhóm"],
    [
      ["banjori", "1.00", "Đặc trưng rõ"],
      ["ramdo", "1.00", "Đặc trưng rõ"],
      ["chinad", "0.99", "Đặc trưng rõ"],
      ["corebot", "0.98", "Đặc trưng rõ"],
      ["simda", "0.90", "Đặc trưng rõ"],
      ["tinba", "0.90", "Đặc trưng rõ"],
      ["benign", "0.86", "Đặc trưng rõ"],
      ["murofet", "0.80", "Trung bình"],
      ["gozi", "0.72", "Từ điển"],
      ["proslikefan", "0.55", "Khó"],
      ["necurs", "0.40", "Ngẫu nhiên đồng nhất"],
      ["matsnu", "0.34", "Từ điển"],
      ["ranbyus", "0.29", "Ngẫu nhiên đồng nhất"],
      ["dircrypt", "0.25", "Ngẫu nhiên đồng nhất"],
      ["suppobox", "0.24", "Từ điển"],
      ["qakbot", "0.16", "Ngẫu nhiên đồng nhất"],
    ],
    [2600, 1500, 4666]
  ),
  h2("5.6. Thảo luận và phân tích lỗi"),
  pr([
    new TextRun({ text: "Nhóm 1 — họ có \"chữ ký\" hình thái rõ ràng. ", bold: true }),
    new TextRun("banjori (nhãn dài 26 ký tự với đuôi gần như cố định), chinad (chữ-số dài đúng 16), ramdo (16 chữ cái), simda (xen kẽ phụ âm/nguyên âm), tinba (đúng 12 chữ cái) được phân loại gần như hoàn hảo. Đặc trưng độ dài và cấu trúc ký tự đủ để nhận diện."),
  ]),
  pr([
    new TextRun({ text: "Nhóm 2 — họ \"ngẫu nhiên đồng nhất\". ", bold: true }),
    new TextRun("qakbot, dircrypt, ranbyus, necurs cùng sinh chuỗi chữ thường ngẫu nhiên với độ dài biến thiên gần trùng nhau. Vì phân phối ký tự và độ dài của chúng gần như không thể phân biệt, mô hình nhầm lẫn nặng trong nội bộ nhóm này (xem Hình 5.5): ví dụ nhiều mẫu dircrypt và ranbyus bị dự đoán thành necurs. Đây là giới hạn về mặt thông tin: nếu chỉ nhìn nhãn tĩnh, ngay cả con người cũng không thể tách các họ này."),
  ]),
  pr([
    new TextRun({ text: "Nhóm 3 — họ từ điển. ", bold: true }),
    new TextRun("suppobox, matsnu, gozi ghép các từ tiếng Anh nên trông giống tên miền lành tính và giống lẫn nhau; suppobox và matsnu bị nhầm qua lại rất nhiều, và một phần benign bị dự đoán nhầm thành các họ này. Đây cũng chính là nguyên nhân khiến recall của bài toán phát hiện chưa đạt tuyệt đối."),
  ]),
  p("Kết luận quan trọng: phát hiện (benign vs DGA) là bài toán dễ hơn nhiều so với phân loại họ. Sai số của phân loại họ chủ yếu không phải do mô hình yếu, mà do bản thân dữ liệu tĩnh không chứa đủ thông tin để tách một số họ. Trong thực tế, thông tin thời gian, seed hoặc ngữ cảnh mạng sẽ cần được bổ sung để phân biệt các họ ngẫu nhiên đồng nhất."),

  // ======================= CHƯƠNG 6 =======================
  h1("CHƯƠNG 6. KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN"),
  h2("6.1. Kết luận"),
  p("Đồ án đã xây dựng thành công một hệ thống học sâu hoàn chỉnh, tái lập được, cho hai bài toán phát hiện và phân loại tên miền DGA. Với thiết kế chuẩn hoá về nhãn SLD nhằm loại rò rỉ TLD, mô hình lai CNN-BiLSTM đạt độ chính xác 94,0% và ROC-AUC 0,9875 ở bài toán phát hiện; BiLSTM đạt 72,6% độ chính xác và macro-F1 0,649 ở bài toán phân loại 16 lớp. Các mô hình học sâu vượt trội baseline Random Forest, đặc biệt về độ cân bằng giữa các lớp. Quan trọng hơn, đồ án làm rõ vì sao phân loại họ khó: một số họ về bản chất không thể tách chỉ bằng phân tích nhãn tĩnh."),
  h2("6.2. Hướng phát triển"),
  bullet("Bổ sung đặc trưng ngữ cảnh: thời điểm truy vấn, chuỗi NXDomain, thông tin WHOIS/passive DNS để tách các họ ngẫu nhiên đồng nhất."),
  bullet("Thử nghiệm kiến trúc mới: Transformer ở mức ký tự, cơ chế attention, hoặc mô hình lai CNN-Transformer."),
  bullet("Xử lý mất cân bằng nâng cao: focal loss, hàm mất mát nhạy chi phí (như LSTM.MI), lấy mẫu lại."),
  bullet("Đánh giá đối kháng (adversarial): kiểm tra độ bền trước các DGA cố tình bắt chước tên miền lành tính (như DeepDGA)."),
  bullet("Mở rộng dữ liệu: dùng nguồn DGA thực tế quy mô lớn (DGArchive), nhiều họ hơn, và kiểm thử khả năng tổng quát hoá sang họ chưa từng thấy (zero-day family)."),

  // ======================= TÀI LIỆU THAM KHẢO =======================
  h1("TÀI LIỆU THAM KHẢO"),
  ...[
    "[1] J. Woodbridge, H. S. Anderson, A. Ahuja, D. Grant, \"Predicting Domain Generation Algorithms with Long Short-Term Memory Networks,\" arXiv:1611.00791, 2016.",
    "[2] H. S. Anderson, J. Woodbridge, B. Filar, \"DeepDGA: Adversarially-Tuned Domain Generation and Detection,\" ACM AISec, 2016.",
    "[3] B. Yu et al., \"Character Level Based Detection of DGA Domain Names,\" IJCNN, 2018.",
    "[4] S. Schiavoni, F. Maggi, L. Cavallaro, S. Zanero, \"Phoenix: DGA-Based Botnet Tracking and Intelligence,\" DIMVA, 2014.",
    "[5] M. Antonakakis et al., \"From Throw-Away Traffic to Bots: Detecting the Rise of DGA-Based Malware,\" USENIX Security, 2012.",
    "[6] D. Plohmann et al., \"A Comprehensive Measurement Study of Domain Generating Malware,\" USENIX Security, 2016.",
    "[7] J. Bader, \"Domain Generation Algorithms — reverse engineering,\" https://github.com/baderj/domain_generation_algorithms.",
    "[8] R. Sivaguru et al., \"Real-Time Detection of Dictionary DGA Network Traffic Using Deep Learning,\" 2020.",
    "[9] D. Tran, H. Mac, V. Tong, H. A. Tran, L. G. Nguyen, \"A LSTM based Framework for Handling Multiclass Imbalance in DGA Botnet Detection,\" Neurocomputing, 2018.",
    "[10] D. P. Kingma, J. Ba, \"Adam: A Method for Stochastic Optimization,\" ICLR, 2015.",
    "[11] S. Hochreiter, J. Schmidhuber, \"Long Short-Term Memory,\" Neural Computation, 1997.",
    "[12] Danh sách tên miền phổ biến (zer0h/top-1000000-domains) và từ điển tiếng Anh (dwyl/english-words), truy cập 2026.",
  ].map((t) => new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { after: 100, line: 340, lineRule: AUTO }, children: [new TextRun({ text: t, size: 24 })] })),
];

// ---- assemble ------------------------------------------------------------
const doc = new Document({
  features: { updateFields: true },
  numbering: {
    config: [
      { reference: "bullets", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 520, hanging: 260 } } } }] },
      { reference: "numbers", levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 520, hanging: 260 } } } }] },
    ],
  },
  styles: {
    default: {
      document: { run: { font: "Times New Roman", size: 26 }, paragraph: { spacing: { line: 360, lineRule: AUTO } } },
      heading1: { run: { font: "Times New Roman", size: 30, bold: true, color: "1F3864" }, paragraph: { spacing: { before: 320, after: 160 } } },
      heading2: { run: { font: "Times New Roman", size: 27, bold: true, color: "2E5496" }, paragraph: { spacing: { before: 240, after: 120 } } },
      heading3: { run: { font: "Times New Roman", size: 26, bold: true, color: "333333" }, paragraph: { spacing: { before: 200, after: 100 } } },
    },
  },
  sections: [{
    properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1440, right: 1440, bottom: 1440, left: 1700 } } },
    footers: {
      default: new Footer({
        children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: "Trang ", size: 20 }), new TextRun({ children: [PageNumber.CURRENT], size: 20 })] })],
      }),
    },
    children: [...titlePage, ...frontMatter, ...body],
  }],
});

Packer.toBuffer(doc).then((buf) => {
  const out = path.join(__dirname, "BaoCao_DGA.docx");
  fs.writeFileSync(out, buf);
  console.log("Wrote", out, "(", buf.length, "bytes )");
});

