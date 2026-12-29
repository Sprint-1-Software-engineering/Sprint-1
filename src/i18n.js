"use strict";

(function () {
  const STORAGE_KEY = "tutorbridge_lang";
  const SUPPORTED = ["tr", "en"];

  const DICT = {
    tr: {
      // Common
      "lang.aria": "Dil seçimi",
      "brand.tagline": "ÖĞRENMENİN EŞİKLERİNİ AŞ",
      "brand.footer": "Öğrenmeyi birlikte yönetiyoruz.",
      "role.teacher": "Öğretmen",
      "role.student": "Öğrenci",
      "role.teacher.plural": "Öğretmenler",
      "role.student.plural": "Öğrenciler",
      "role.teacher.mine": "Öğretmenlerim",
      "role.student.mine": "Öğrencilerim",
      "role.teacher.unit": "öğretmen",
      "role.student.unit": "öğrenci",
      "nav.menuOpen": "Menüyü aç",
      "nav.menuClose": "Menüyü kapat",
      "nav.logout": "Çıkış",
      "pw.show": "Şifreyi göster",
      "pw.hide": "Şifreyi gizle",

      // Login page
      "login.title": "TutorBridge | Giriş",
      "login.heroHeading": "Her dersin bir sonraki adımı.",
      "login.heroDesc": "Öğretmenlerin öğrencileriyle bağ kurduğu, derslerin planlandığı ve öğrenme materyallerinin paylaşıldığı tek yer.",
      "login.feat1.title": "Bağlantılar",
      "login.feat1.desc": "Öğretmen ve öğrencileri bir arada tutar",
      "login.feat2.title": "Ders planlama",
      "login.feat2.desc": "Uygun zamanı kolayca seçer",
      "login.feat3.title": "Ödev paylaşımı",
      "login.feat3.desc": "Materyallere tek yerden ulaşır",
      "login.welcome": "Tekrar hoş geldiniz",
      "login.heading": "Hesabınıza giriş yapın",
      "login.emailLabel": "E-posta adresi",
      "login.emailPlaceholder": "ornek@eposta.com",
      "login.passwordLabel": "Şifre",
      "login.passwordPlaceholder": "Şifrenizi girin",
      "login.roleLegend": "Giriş türü",
      "login.roleTeacherDesc": "Öğrenci ve dersleri yönetirim",
      "login.roleStudentDesc": "Derslere ve ödevlere katılırım",
      "login.submit": "Giriş yap",
      "login.submitting": "Giriş yapılıyor...",
      "login.redirecting": "Yönlendiriliyorsunuz...",
      "login.noAccount": "Hesabınız yok mu?",
      "login.signupLink": "Hemen kayıt olun",
      "login.err.emailEmpty": "E-posta adresinizi girin.",
      "login.err.emailInvalid": "Geçerli bir e-posta adresi girin.",
      "login.err.passwordEmpty": "Şifrenizi girin.",
      "login.err.roleEmpty": "Giriş türünü seçin.",
      "login.err.failed": "Giriş yapılamadı.",
      "login.err.invalidCreds": "E-posta veya şifre hatalı.",
      "login.err.throttled": "Çok fazla başarısız deneme. Lütfen daha sonra tekrar deneyin.",
      "login.err.profile": "Kullanıcı bilgisi alınamadı.",
      "login.err.notTeacher": "Bu hesap öğretmen hesabı değil.",
      "login.err.notStudent": "Bu hesap öğrenci hesabı değil.",
      "login.err.approvalPending": "Öğretmen hesabınız henüz yönetici onayı bekliyor. Onaylandıktan sonra giriş yapabilirsiniz.",
      "login.err.approvalRejected": "Öğretmen başvurunuz onaylanmadı.",

      // Register page
      "register.title": "TutorBridge | Kayıt Ol",
      "register.heroHeading": "Yeni bir öğrenme yolculuğu.",
      "register.heroDesc": "Öğretmen veya öğrenci olarak TutorBridge'e katılın, derslerinizi ve materyallerinizi tek bir yerde yönetin.",
      "register.feat1.title": "Kolay bağlantı",
      "register.feat1.desc": "Dilediğiniz öğretmenle güvenle buluşun",
      "register.feat2.title": "Dersleri organize edin",
      "register.feat2.desc": "Planlarınızın hepsini tek yerden görün",
      "register.feat3.title": "Materyale ulaşın",
      "register.feat3.desc": "Ödevlerinizi kaybetmeyin",
      "register.welcome": "TutorBridge'e katılın",
      "register.heading": "Yeni hesap oluşturun",
      "register.firstNameLabel": "Ad",
      "register.firstNamePlaceholder": "Adınız",
      "register.lastNameLabel": "Soyad",
      "register.lastNamePlaceholder": "Soyadınız",
      "register.roleLegend": "Hesap türü",
      "register.roleTeacherDesc": "Ders ve ödevleri yönetirim",
      "register.roleStudentDesc": "Derslere ve ödevlere katılırım",
      "register.teacherNotice": "Öğretmen hesapları doğrudan açılmaz; kayıt sonrasında başvurunuz yönetici onayına gönderilir.",
      "register.passwordPlaceholder": "En az 12 karakter",
      "register.confirmLabel": "Şifre tekrar",
      "register.confirmPlaceholder": "Şifrenizi tekrar girin",
      "register.termsPrefix": "Kullanım koşullarını ve gizlilik politikasını kabul ediyorum.",
      "register.submit": "Hesap oluştur",
      "register.submitTeacher": "Onay için başvuru gönder",
      "register.submitting": "Hesap oluşturuluyor...",
      "register.submittingTeacher": "Başvurunuz gönderiliyor...",
      "register.created": "Hesap oluşturuldu",
      "register.hasAccount": "Zaten hesabınız var mı?",
      "register.loginLink": "Giriş yapın",
      "register.err.firstName": "Adınızı girin.",
      "register.err.lastName": "Soyadınızı girin.",
      "register.err.role": "Hesap türünüzü seçin.",
      "register.err.passwordMin": "Şifre en az 12 karakter olmalıdır.",
      "register.err.passwordMax": "Şifre en fazla 128 karakter olmalıdır.",
      "register.err.confirmEmpty": "Şifrenizi tekrar girin.",
      "register.err.confirmMismatch": "Şifreler eşleşmiyor.",
      "register.err.terms": "Devam etmek için koşulları kabul edin.",
      "register.err.failed": "Kayıt oluşturulamadı.",
      "register.err.conflict": "Bu e-posta adresiyle kayıtlı bir hesap veya bekleyen başvuru zaten var.",

      // Teacher approval pending screen
      "approval.badge": "Onay Bekliyor",
      "approval.heading": "Onay için isteğiniz gönderildi",
      "approval.desc": "Öğretmen başvurunuz alındı ve yönetici onayına iletildi. Hesabınız incelenip onaylandıktan sonra giriş ekranından oturum açabilirsiniz.",
      "approval.applicant": "Başvuran",
      "approval.email": "E-posta",
      "approval.status": "Durum",
      "approval.statusValue": "Yönetici onayı bekleniyor",
      "approval.backLogin": "Giriş ekranına dön",

      // Workspace shell & nav
      "ws.loadingProfile": "Profiliniz yükleniyor…",
      "ws.signInAgain": "Yeniden giriş yapın",
      "ws.retry": "Tekrar dene",
      "ws.sessionEnded": "Devam etmek için giriş yapın. Tamamlanmamış değişiklikler otomatik gönderilmez.",
      "ws.sessionChanged": "Oturumunuz değişti. Lütfen yeniden giriş yapın.",
      "ws.sessionExpired": "Oturum süreniz doldu. Lütfen yeniden giriş yapın.",
      "ws.roleUnavailable": "Çalışma alanı rolü kullanılamıyor.",
      "ws.academicYear": "{start}–{end} Akademik Yılı",
      "ws.panelName": "{role} Paneli",
      "ws.menuHeading": "{role} MENÜSÜ",
      "ws.nav.aria": "Ana menü",
      "ws.nav.overview": "Genel Bakış",
      "ws.nav.lessons": "Derslerim",
      "ws.nav.schedule": "Ders Programı",
      "ws.nav.assignments": "Materyaller",
      "ws.sidebar.hoursTitle": "Ders saatleri",
      "ws.sidebar.hoursTeacher": "Müsait olduğunuz saatleri paylaşın.",
      "ws.sidebar.hoursStudent": "Uygun ders saatlerini inceleyin.",
      "ws.sidebar.goSchedule": "Programa git",

      // Overview
      "ws.overview.welcome": "Hoş geldiniz, ",
      "ws.overview.descTeacher": "Derslerinizi, öğrencilerinizi ve programınızı buradan yönetebilirsiniz.",
      "ws.overview.descStudent": "Derslerinizi, öğretmenlerinizi ve materyallerinizi buradan takip edebilirsiniz.",
      "ws.overview.approvedLessons": "Onaylı dersler",
      "ws.overview.lessonUnit": "ders",
      "ws.overview.materials": "Paylaşılan materyaller",
      "ws.overview.fileUnit": "dosya",

      // Notifications
      "ws.notif.pending": "{count} ders talebi onayınızı bekliyor · Talepleri gör →",
      "ws.notif.cancelled": "{count} ders öğrenci tarafından iptal edildi{detail} · İptalleri gör →",
      "ws.notif.cancelledByTeacher": "{count} ders öğretmen tarafından iptal edildi{detail} · İptalleri gör →",
      "ws.notif.dismiss": "Kapat",

      // Connections
      "ws.conn.refresh": "Bağlantıları yenile",
      "ws.conn.studentEmail": "Öğrenci e-postası",
      "ws.conn.createInvite": "Davet oluştur",
      "ws.conn.inviteCode": "Davet kodu",
      "ws.conn.acceptInvite": "Daveti kabul et",
      "ws.conn.choose": "Bir bağlantı seçin",
      "ws.conn.inviteCreated": "{code} davet kodunu öğrencinizle paylaşın. Son geçerlilik: {expires}.",
      "ws.conn.inviteAccepted": "Davet kabul edildi.",

      // Assignments
      "ws.assign.title": "Materyaller",
      "ws.assign.refresh": "Materyalleri yenile",
      "ws.assign.student": "Bağlı öğrenci",
      "ws.assign.fieldTitle": "Başlık",
      "ws.assign.instructions": "Açıklama",
      "ws.assign.file": "Dosya",
      "ws.assign.fileHint": "PDF, JPEG veya PNG, en fazla 10 MiB.",
      "ws.assign.share": "Materyal paylaş",
      "ws.assign.shared": "Materyal paylaşıldı.",
      "ws.assign.loading": "Materyal yükleniyor…",
      "ws.assign.download": "İndir: {file}",
      "ws.assign.downloading": "İndiriliyor…",
      "ws.assign.downloadRequested": "İndirme başlatıldı.",

      // Schedule & Calendar
      "ws.sched.title": "Ders Programı",
      "ws.sched.descTeacher": "Bir saati açmak veya kapatmak için seçin. Her aralık 1 saattir.",
      "ws.sched.descStudent": "Ders talep etmek için açık renkli bir saat seçin. Her aralık 1 saattir.",
      "ws.sched.editSubjects": "Verdiğim dersler",
      "ws.sched.prevWeek": "Önceki hafta",
      "ws.sched.nextWeek": "Sonraki hafta",
      "ws.sched.thisWeek": "Bu hafta",
      "ws.sched.jumpDate": "Tarihe git",
      "ws.sched.teacher": "Öğretmen",
      "ws.sched.load": "Programı yenile",
      "ws.sched.keyOpen": "Müsait",
      "ws.sched.keyClosed": "Kapalı",
      "ws.sched.keyPending": "Onay bekliyor",
      "ws.sched.keyApproved": "Onaylandı",
      "ws.sched.hourCol": "Saat",
      "ws.sched.listTeacher": "Haftalık liste ve özel saat ekleme",
      "ws.sched.listStudent": "Haftalık liste",
      "ws.sched.slotStarts": "Başlangıç zamanı",
      "ws.sched.slotEnds": "Bitiş zamanı",
      "ws.sched.publish": "Saat yayınla",
      "ws.sched.published": "Müsait saat yayınlandı.",
      "ws.sched.removeSlot": "Saati kaldır",
      "ws.sched.requestLesson": "Ders talep et",
      "ws.sched.chooseTeacher": "Takvimi görmek için öğretmen seçin.",
      "ws.sched.noTeacher": "Önce Öğretmenlerim bölümünden davet kodunuzu girin.",
      "ws.sched.pastSlot": "Bu saat geçti. Lütfen başka bir saat seçin.",
      "ws.sched.saving": "Kaydediliyor…",
      "ws.sched.reqSent": "Talebiniz öğretmene iletildi. Durumu Derslerim ekranından takip edebilirsiniz.",
      "ws.sched.slotClosed": "Saat kapatıldı.",
      "ws.sched.slotOpened": "Saat öğrencilere açıldı.",
      "ws.sched.cellClosed": "Kapalı",
      "ws.sched.cellApproved": "Onaylandı",
      "ws.sched.cellApprovedShort": "Dolu",
      "ws.sched.cellPending": "Onay bekliyor",
      "ws.sched.cellPendingShort": "Bekliyor",
      "ws.sched.cellPast": "Geçti",
      "ws.sched.cellPartialShort": "Liste",
      "ws.sched.cellPartial": "Farklı saat aralığı, haftalık listeye bakın",
      "ws.sched.cellOpenTeacher": "Saati kapat",
      "ws.sched.cellClosedTeacher": "Saati aç",
      "ws.sched.cellOpenStudent": "Ders talep et",

      // Subjects dialog
      "ws.subj.title": "Verdiğim dersler",
      "ws.subj.desc": "Öğrencileriniz saat seçtikten sonra bu listeden bir ders seçebilir.",
      "ws.subj.label": "Ders adı",
      "ws.subj.placeholder": "Örn. Matematik",
      "ws.subj.add": "Ekle",
      "ws.subj.remove": "Kaldır",
      "ws.subj.removeAria": "{name} dersini kaldır",
      "ws.subj.cancel": "Vazgeç",
      "ws.subj.save": "Kaydet",
      "ws.subj.saved": "Ders listesi kaydedildi.",
      "ws.subj.errEmpty": "Ders adı girin.",
      "ws.subj.errMax": "En fazla 30 ders ekleyebilirsiniz.",
      "ws.subj.errDup": "Bu ders zaten listede.",

      // Request dialog
      "ws.req.title": "Ders talebi",
      "ws.req.chooseSubject": "Ders seçin",
      "ws.req.noteLabel": "Öğretmene not (isteğe bağlı)",
      "ws.req.notePlaceholder": "Hangi konuya çalışmak istersiniz?",
      "ws.req.cancel": "Vazgeç",
      "ws.req.send": "Talep gönder",

      // Lessons & filters
      "ws.lessons.title": "Derslerim",
      "ws.lessons.desc": "Ders talepleri ve randevular cihazınızın saat diliminde gösterilir.",
      "ws.lessons.rangeAria": "Ders aralığı",
      "ws.lessons.all": "Tümü",
      "ws.lessons.week": "Hafta",
      "ws.lessons.day": "Gün",
      "ws.lessons.prevPeriod": "Önceki dönem",
      "ws.lessons.nextPeriod": "Sonraki dönem",
      "ws.lessons.today": "Bugün",
      "ws.lessons.statusLabel": "Durum",
      "ws.lessons.statusAll": "Tüm durumlar",
      "ws.lessons.statusPending": "Onay bekliyor",
      "ws.lessons.statusApproved": "Onaylandı",
      "ws.lessons.statusRejected": "Reddedildi",
      "ws.lessons.statusCancelled": "İptal edildi",
      "ws.lessons.customRange": "Özel tarih aralığı",
      "ws.lessons.from": "Başlangıç",
      "ws.lessons.to": "Bitiş",
      "ws.lessons.apply": "Filtrele",
      "ws.lessons.clear": "Temizle",
      "ws.lessons.count": "{count} ders",
      "ws.lessons.empty": "Bu aralıkta seçilen duruma uygun ders yok.",
      "ws.lessons.studentNote": "Öğrenci notu · {note}",
      "ws.lessons.rejectReason": "Ret açıklaması · {reason}",
      "ws.lessons.cancelledByStudent": "Öğrenci tarafından iptal edildi",
      "ws.lessons.cancelledByTeacher": "Öğretmen tarafından iptal edildi",
      "ws.lessons.approve": "Onayla",
      "ws.lessons.reject": "Reddet",
      "ws.lessons.cancel": "Dersi iptal et",
      "ws.lessons.statusUpdated.approved": "Ders onaylandı.",
      "ws.lessons.statusUpdated.rejected": "Ders talebi reddedildi.",
      "ws.lessons.statusUpdated.cancelled": "Ders iptal edildi.",
      "ws.lessons.reloadHint": "Listeyi yenilemek için Filtrele'ye tıklayın.",

      // Reject dialog
      "ws.reject.title": "Ders talebini reddet",
      "ws.reject.label": "Öğrenciye açıklama (isteğe bağlı)",
      "ws.reject.placeholder": "İsterseniz başka bir saat önerebilirsiniz.",
      "ws.reject.cancel": "Vazgeç",
      "ws.reject.confirm": "Talebi reddet",

      // Generic states & errors
      "ws.working": "İşleniyor…",
      "ws.loading": "Yükleniyor…",
      "ws.noResults": "Kayıt bulunamadı.",
      "ws.err.range": "Başlangıç zamanı bitiş zamanından önce olmalıdır.",
      "ws.err.403": "Bu işlem için yetkiniz yok.",
      "ws.err.404": "İlgili kayıt veya uç nokta bulunamadı.",
      "ws.err.409": "Bu kayıt siz işlem yaparken değişti. Yenileyip tekrar deneyin.",
      "ws.err.413": "Dosya boyutu en fazla 10 MiB olabilir.",
      "ws.err.415": "Geçerli bir PDF, JPEG veya PNG dosyası seçin.",
      "ws.err.503": "Bu servis şu anda kullanılamıyor.",
      "ws.err.generic": "İstek başarısız oldu ({status}).",
    },

    en: {
      // Common
      "lang.aria": "Language selection",
      "brand.tagline": "BEYOND LEARNING THRESHOLDS",
      "brand.footer": "Managing learning together.",
      "role.teacher": "Teacher",
      "role.student": "Student",
      "role.teacher.plural": "Teachers",
      "role.student.plural": "Students",
      "role.teacher.mine": "My Teachers",
      "role.student.mine": "My Students",
      "role.teacher.unit": "teachers",
      "role.student.unit": "students",
      "nav.menuOpen": "Open menu",
      "nav.menuClose": "Close menu",
      "nav.logout": "Sign out",
      "pw.show": "Show password",
      "pw.hide": "Hide password",

      // Login page
      "login.title": "TutorBridge | Sign In",
      "login.heroHeading": "The next step in every lesson.",
      "login.heroDesc": "One place where teachers connect with students, schedule lessons, and share learning materials.",
      "login.feat1.title": "Connections",
      "login.feat1.desc": "Keeps teachers and students connected",
      "login.feat2.title": "Lesson scheduling",
      "login.feat2.desc": "Pick available times effortlessly",
      "login.feat3.title": "Assignments",
      "login.feat3.desc": "Access all study materials in one place",
      "login.welcome": "Welcome back",
      "login.heading": "Sign in to your account",
      "login.emailLabel": "Email address",
      "login.emailPlaceholder": "name@example.com",
      "login.passwordLabel": "Password",
      "login.passwordPlaceholder": "Enter your password",
      "login.roleLegend": "Sign-in role",
      "login.roleTeacherDesc": "Manage students and lessons",
      "login.roleStudentDesc": "Join lessons and view assignments",
      "login.submit": "Sign in",
      "login.submitting": "Signing in...",
      "login.redirecting": "Redirecting...",
      "login.noAccount": "Don't have an account?",
      "login.signupLink": "Create one now",
      "login.err.emailEmpty": "Enter your email address.",
      "login.err.emailInvalid": "Enter a valid email address.",
      "login.err.passwordEmpty": "Enter your password.",
      "login.err.roleEmpty": "Select your sign-in role.",
      "login.err.failed": "Could not sign in.",
      "login.err.invalidCreds": "Invalid email or password.",
      "login.err.throttled": "Too many failed attempts. Please try again later.",
      "login.err.profile": "Could not load your profile.",
      "login.err.notTeacher": "This account is not a teacher account.",
      "login.err.notStudent": "This account is not a student account.",
      "login.err.approvalPending": "Your teacher account is still pending admin approval. You can sign in once it is approved.",
      "login.err.approvalRejected": "Your teacher application was not approved.",

      // Register page
      "register.title": "TutorBridge | Sign Up",
      "register.heroHeading": "Start a new learning journey.",
      "register.heroDesc": "Join TutorBridge as a teacher or student to organize your lessons and study materials in one place.",
      "register.feat1.title": "Easy connections",
      "register.feat1.desc": "Connect securely with your teacher",
      "register.feat2.title": "Organize lessons",
      "register.feat2.desc": "See your entire schedule at a glance",
      "register.feat3.title": "Access materials",
      "register.feat3.desc": "Never lose track of assignments",
      "register.welcome": "Join TutorBridge",
      "register.heading": "Create a new account",
      "register.firstNameLabel": "First name",
      "register.firstNamePlaceholder": "Your first name",
      "register.lastNameLabel": "Last name",
      "register.lastNamePlaceholder": "Your last name",
      "register.roleLegend": "Account type",
      "register.roleTeacherDesc": "Manage lessons and assignments",
      "register.roleStudentDesc": "Join lessons and view assignments",
      "register.teacherNotice": "Teacher accounts are not activated immediately; your registration will be sent for administrator approval.",
      "register.passwordPlaceholder": "At least 12 characters",
      "register.confirmLabel": "Confirm password",
      "register.confirmPlaceholder": "Re-enter your password",
      "register.termsPrefix": "I agree to the Terms of Use and Privacy Policy.",
      "register.submit": "Create account",
      "register.submitTeacher": "Submit for approval",
      "register.submitting": "Creating account...",
      "register.submittingTeacher": "Submitting application...",
      "register.created": "Account created",
      "register.hasAccount": "Already have an account?",
      "register.loginLink": "Sign in",
      "register.err.firstName": "Enter your first name.",
      "register.err.lastName": "Enter your last name.",
      "register.err.role": "Select an account type.",
      "register.err.passwordMin": "Password must be at least 12 characters.",
      "register.err.passwordMax": "Password must be at most 128 characters.",
      "register.err.confirmEmpty": "Re-enter your password.",
      "register.err.confirmMismatch": "Passwords do not match.",
      "register.err.terms": "Accept the terms to continue.",
      "register.err.failed": "Could not create account.",
      "register.err.conflict": "An account or pending application with this email already exists.",

      // Teacher approval pending screen
      "approval.badge": "Pending Approval",
      "approval.heading": "Your approval request has been sent",
      "approval.desc": "Your teacher registration has been received and sent for administrator approval. Once approved, you will be able to sign in.",
      "approval.applicant": "Applicant",
      "approval.email": "Email",
      "approval.status": "Status",
      "approval.statusValue": "Awaiting administrator approval",
      "approval.backLogin": "Back to sign in",

      // Workspace shell & nav
      "ws.loadingProfile": "Loading your profile…",
      "ws.signInAgain": "Sign in again",
      "ws.retry": "Retry",
      "ws.sessionEnded": "Sign in to continue. Unfinished changes will not be sent automatically.",
      "ws.sessionChanged": "Your session changed. Sign in again.",
      "ws.sessionExpired": "Your session expired. Sign in again.",
      "ws.roleUnavailable": "Workspace role is unavailable.",
      "ws.academicYear": "{start}–{end} Academic Year",
      "ws.panelName": "{role} Portal",
      "ws.menuHeading": "{role} MENU",
      "ws.nav.aria": "Main navigation",
      "ws.nav.overview": "Overview",
      "ws.nav.lessons": "My Lessons",
      "ws.nav.schedule": "Schedule",
      "ws.nav.assignments": "Materials",
      "ws.sidebar.hoursTitle": "Lesson hours",
      "ws.sidebar.hoursTeacher": "Share your available hours.",
      "ws.sidebar.hoursStudent": "Browse available lesson slots.",
      "ws.sidebar.goSchedule": "Go to schedule",

      // Overview
      "ws.overview.welcome": "Welcome, ",
      "ws.overview.descTeacher": "Manage your lessons, students, and schedule from here.",
      "ws.overview.descStudent": "Track your lessons, teachers, and materials from here.",
      "ws.overview.approvedLessons": "Approved lessons",
      "ws.overview.lessonUnit": "lessons",
      "ws.overview.materials": "Shared materials",
      "ws.overview.fileUnit": "files",

      // Notifications
      "ws.notif.pending": "{count} lesson request(s) awaiting your approval · View requests →",
      "ws.notif.cancelled": "{count} lesson(s) cancelled by student{detail} · View cancelled →",
      "ws.notif.cancelledByTeacher": "{count} lesson(s) cancelled by teacher{detail} · View cancelled →",
      "ws.notif.dismiss": "Dismiss",

      // Connections
      "ws.conn.refresh": "Refresh connections",
      "ws.conn.studentEmail": "Student email",
      "ws.conn.createInvite": "Create invitation",
      "ws.conn.inviteCode": "Invitation code",
      "ws.conn.acceptInvite": "Accept invitation",
      "ws.conn.choose": "Choose a connection",
      "ws.conn.inviteCreated": "Share code {code} with your student. Expires {expires}.",
      "ws.conn.inviteAccepted": "Invitation accepted.",

      // Assignments
      "ws.assign.title": "Materials",
      "ws.assign.refresh": "Refresh materials",
      "ws.assign.student": "Connected student",
      "ws.assign.fieldTitle": "Title",
      "ws.assign.instructions": "Instructions",
      "ws.assign.file": "File",
      "ws.assign.fileHint": "PDF, JPEG or PNG, up to 10 MiB.",
      "ws.assign.share": "Share material",
      "ws.assign.shared": "Material shared.",
      "ws.assign.loading": "Loading material…",
      "ws.assign.download": "Download {file}",
      "ws.assign.downloading": "Downloading…",
      "ws.assign.downloadRequested": "Download started.",

      // Schedule & Calendar
      "ws.sched.title": "Schedule",
      "ws.sched.descTeacher": "Click any slot to open or close availability. Each slot is 1 hour.",
      "ws.sched.descStudent": "Select a highlighted slot to request a lesson. Each slot is 1 hour.",
      "ws.sched.editSubjects": "My subjects",
      "ws.sched.prevWeek": "Previous week",
      "ws.sched.nextWeek": "Next week",
      "ws.sched.thisWeek": "This week",
      "ws.sched.jumpDate": "Go to date",
      "ws.sched.teacher": "Teacher",
      "ws.sched.load": "Refresh schedule",
      "ws.sched.keyOpen": "Available",
      "ws.sched.keyClosed": "Closed",
      "ws.sched.keyPending": "Pending approval",
      "ws.sched.keyApproved": "Approved",
      "ws.sched.hourCol": "Time",
      "ws.sched.listTeacher": "Weekly list & custom slot",
      "ws.sched.listStudent": "Weekly list",
      "ws.sched.slotStarts": "Slot starts",
      "ws.sched.slotEnds": "Slot ends",
      "ws.sched.publish": "Publish slot",
      "ws.sched.published": "Availability slot published.",
      "ws.sched.removeSlot": "Remove slot",
      "ws.sched.requestLesson": "Request lesson",
      "ws.sched.chooseTeacher": "Select a teacher to view the schedule.",
      "ws.sched.noTeacher": "Accept a teacher invitation in My Teachers first.",
      "ws.sched.pastSlot": "This slot is in the past. Please choose another time.",
      "ws.sched.saving": "Saving…",
      "ws.sched.reqSent": "Your request was sent to the teacher. Track its status in My Lessons.",
      "ws.sched.slotClosed": "Slot closed.",
      "ws.sched.slotOpened": "Slot opened for students.",
      "ws.sched.cellClosed": "Closed",
      "ws.sched.cellApproved": "Approved",
      "ws.sched.cellApprovedShort": "Booked",
      "ws.sched.cellPending": "Pending approval",
      "ws.sched.cellPendingShort": "Pending",
      "ws.sched.cellPast": "Past",
      "ws.sched.cellPartialShort": "List",
      "ws.sched.cellPartial": "Custom interval, check weekly list below",
      "ws.sched.cellOpenTeacher": "Close slot",
      "ws.sched.cellClosedTeacher": "Open slot",
      "ws.sched.cellOpenStudent": "Request lesson",

      // Subjects dialog
      "ws.subj.title": "My subjects",
      "ws.subj.desc": "Students can pick one of these subjects when requesting a lesson.",
      "ws.subj.label": "Subject name",
      "ws.subj.placeholder": "e.g. Mathematics",
      "ws.subj.add": "Add",
      "ws.subj.remove": "Remove",
      "ws.subj.removeAria": "Remove {name}",
      "ws.subj.cancel": "Cancel",
      "ws.subj.save": "Save",
      "ws.subj.saved": "Subject list saved.",
      "ws.subj.errEmpty": "Enter a subject name.",
      "ws.subj.errMax": "You can add at most 30 subjects.",
      "ws.subj.errDup": "This subject is already listed.",

      // Request dialog
      "ws.req.title": "Lesson request",
      "ws.req.chooseSubject": "Select a subject",
      "ws.req.noteLabel": "Note for teacher (optional)",
      "ws.req.notePlaceholder": "Which topic would you like to work on?",
      "ws.req.cancel": "Cancel",
      "ws.req.send": "Send request",

      // Lessons & filters
      "ws.lessons.title": "My Lessons",
      "ws.lessons.desc": "Lesson requests and bookings are displayed in your device's local timezone.",
      "ws.lessons.rangeAria": "Lesson range",
      "ws.lessons.all": "All",
      "ws.lessons.week": "Week",
      "ws.lessons.day": "Day",
      "ws.lessons.prevPeriod": "Previous period",
      "ws.lessons.nextPeriod": "Next period",
      "ws.lessons.today": "Today",
      "ws.lessons.statusLabel": "Status",
      "ws.lessons.statusAll": "All statuses",
      "ws.lessons.statusPending": "Pending approval",
      "ws.lessons.statusApproved": "Approved",
      "ws.lessons.statusRejected": "Rejected",
      "ws.lessons.statusCancelled": "Cancelled",
      "ws.lessons.customRange": "Custom date range",
      "ws.lessons.from": "From",
      "ws.lessons.to": "To",
      "ws.lessons.apply": "Apply filters",
      "ws.lessons.clear": "Clear filters",
      "ws.lessons.count": "{count} lesson(s)",
      "ws.lessons.empty": "No lessons match the selected period and status.",
      "ws.lessons.studentNote": "Student note · {note}",
      "ws.lessons.rejectReason": "Rejection reason · {reason}",
      "ws.lessons.cancelledByStudent": "Cancelled by student",
      "ws.lessons.cancelledByTeacher": "Cancelled by teacher",
      "ws.lessons.approve": "Approve",
      "ws.lessons.reject": "Reject",
      "ws.lessons.cancel": "Cancel lesson",
      "ws.lessons.statusUpdated.approved": "Lesson approved.",
      "ws.lessons.statusUpdated.rejected": "Lesson request rejected.",
      "ws.lessons.statusUpdated.cancelled": "Lesson cancelled.",
      "ws.lessons.reloadHint": "Click Apply filters to reload the list.",

      // Reject dialog
      "ws.reject.title": "Reject lesson request",
      "ws.reject.label": "Message to student (optional)",
      "ws.reject.placeholder": "Optionally suggest another time.",
      "ws.reject.cancel": "Cancel",
      "ws.reject.confirm": "Reject request",

      // Generic states & errors
      "ws.working": "Working…",
      "ws.loading": "Loading…",
      "ws.noResults": "No results.",
      "ws.err.range": "From must be earlier than To.",
      "ws.err.403": "You do not have access to this action.",
      "ws.err.404": "The item or endpoint is unavailable.",
      "ws.err.409": "This changed while you were working. Refresh and try again.",
      "ws.err.413": "Files must be at most 10 MiB.",
      "ws.err.415": "Choose a valid PDF, JPEG or PNG file.",
      "ws.err.503": "This service is not available yet.",
      "ws.err.generic": "Request failed ({status}).",
    },
  };

  let current = (() => {
    try {
      const saved = localStorage.getItem(STORAGE_KEY);
      if (SUPPORTED.includes(saved)) return saved;
    } catch {}
    return "tr";
  })();

  const listeners = new Set();

  function t(key, vars) {
    let text = (DICT[current] && DICT[current][key]) || DICT.tr[key] || key;
    if (vars) {
      for (const [k, v] of Object.entries(vars)) {
        text = text.replaceAll("{" + k + "}", String(v));
      }
    }
    return text;
  }

  function locale() {
    return current === "en" ? "en-US" : "tr-TR";
  }

  function updateSwitchers() {
    document.querySelectorAll("[data-lang-btn]").forEach((btn) => {
      const active = btn.dataset.langBtn === current;
      btn.setAttribute("aria-pressed", String(active));
      btn.classList.toggle("active", active);
    });
    document.querySelectorAll(".lang-switch").forEach((group) => {
      group.setAttribute("aria-label", t("lang.aria"));
    });
  }

  function apply(root = document) {
    document.documentElement.lang = current;
    const titleKey = document.documentElement.dataset.i18nTitle;
    if (titleKey) document.title = t(titleKey);
    root.querySelectorAll("[data-i18n]").forEach((el) => {
      el.textContent = t(el.dataset.i18n);
    });
    root.querySelectorAll("[data-i18n-placeholder]").forEach((el) => {
      el.placeholder = t(el.dataset.i18nPlaceholder);
    });
    root.querySelectorAll("[data-i18n-aria-label]").forEach((el) => {
      el.setAttribute("aria-label", t(el.dataset.i18nAriaLabel));
    });
    root.querySelectorAll("[data-i18n-title]").forEach((el) => {
      if (el !== document.documentElement) el.title = t(el.dataset.i18nTitle);
    });
    updateSwitchers();
  }

  function setLang(lang) {
    if (!SUPPORTED.includes(lang)) return;
    current = lang;
    try { localStorage.setItem(STORAGE_KEY, lang); } catch {}
    apply(document);
    listeners.forEach((fn) => {
      try { fn(current); } catch {}
    });
  }

  function mountSwitchers() {
    document.querySelectorAll("[data-lang-btn]").forEach((btn) => {
      if (btn.dataset.langBound) return;
      btn.dataset.langBound = "1";
      btn.addEventListener("click", () => setLang(btn.dataset.langBtn));
    });
    apply(document);
  }

  function onChange(fn) {
    listeners.add(fn);
    return () => listeners.delete(fn);
  }

  window.TB_I18N = {
    getLang: () => current,
    setLang,
    t,
    locale,
    apply,
    mountSwitchers,
    onChange,
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", mountSwitchers);
  } else {
    mountSwitchers();
  }
})();
