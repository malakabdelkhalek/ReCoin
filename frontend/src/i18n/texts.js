// Every text of the public pages in the three languages. Keep the same keys in each one.
const en = {
  nav: { login: "Login", register: "Register", logout: "Logout", open: "Open menu", close: "Close menu", language: "Language", unread: "Notifications, {n} unread" },
  links: {
    "/declare": "Declare Waste", "/pickups": "Pickups", "/wallet": "My Coins", "/offers": "Offers", "/map": "Map",
    "/collector/pickups": "Pickup Requests", "/collector/validate": "Scan & Validate", "/collector/business-pickups": "Business Pickups", "/collector/lots": "Lots",
    "/business/offers": "My Offers", "/business/coupons": "Coupons", "/business/pickups": "Pickups", "/business/eco-points": "Eco Points",
    "/factory/lots": "Lots", "/factory/orders": "Orders", "/admin/pending": "Pending Accounts",
  },
  intro: {
    label: "Introduction", skip: "Skip", again: "Watch the intro",
    steps: ["Aslema. We're so happy you're here.", "This is Tunisia today.", "It can change.", "This is what we're protecting.", "Start with one bottle."],
  },
  hero: { title: "Your empty bottle is worth something.", join: "Create an account", bottles: "Plastic bottles", coins: "Coins", each: "{n} each", less: "Fewer bottles", more: "More bottles" },
  fact: { title: "In 2026, 85% of the waste cleaned off Tunisia's beaches was plastic.", source: "Source: Apal, June 2026", photo: "Photo: a river in Jendouba" },
  story: [
    { title: "Declare it.", text: "Say what you sorted. Ask for a pickup at home, or take it to a drop-off point." },
    { title: "Get it weighed.", text: "The collector scans your QR code and enters the real quantity. Only that quantity counts." },
    { title: "Get paid in Coins.", text: "They land in your wallet right away, ready to spend." },
  ],
  spend: { title: "Spend your Coins around the corner.", text: "Swap them for a coffee, a gym discount or whatever local businesses put on offer." },
  roles: {
    citizen: { name: "Citizens", text: "Declare waste, ask for a pickup and swap Coins for local offers.", join: "Join as a citizen" },
    collector: { name: "Collectors", text: "Accept pickups near you, then sell sorted lots to factories.", join: "Join as a collector" },
    business: { name: "Businesses", text: "Get your waste collected every week and bring new customers in.", join: "Join as a business" },
    factory: { name: "Factories", text: "Order sorted material and see where each lot came from.", join: "Join as a factory" },
  },
  end: { title: "Start with the one on your table." },
  footer: { about: "ReCoin is a student web project by Tasnim Ahmadi, Malak Abdelkhalek and Ayoub Ben Tili, TEK-UP University, 2026/2027.", photos: "Photos:" },
  auth: {
    username: "Username", email: "Email", password: "Password", phone: "Phone (optional)", address: "Address (optional)", type: "Account type",
    loginTitle: "Log in to ReCoin", loginSide: "Welcome back. What did you empty today?", loginBusy: "Logging in…", noAccount: "No account yet?",
    registerTitle: "Create your ReCoin account", registerSide: "One account. Every bottle counts.", registerBusy: "Creating account…", hasAccount: "Already have an account?",
    created: "Account created. Please log in.", wrong: "Wrong username or password.", failed: "Something went wrong. Please try again.", offline: "Can't reach the server. Check that it is running.",
    registerFailed: "Registration failed.", approval: "An admin checks this type of account first. You can log in, and your tools open once you are approved.",
    citizen: "Citizen", business: "Business", collector: "Collector", factory: "Factory",
  },
};

const fr = {
  nav: { login: "Connexion", register: "Inscription", logout: "Déconnexion", open: "Ouvrir le menu", close: "Fermer le menu", language: "Langue", unread: "Notifications, {n} non lues" },
  links: {
    "/declare": "Déclarer", "/pickups": "Collectes", "/wallet": "Mes Coins", "/offers": "Offres", "/map": "Carte",
    "/collector/pickups": "Demandes", "/collector/validate": "Scanner et valider", "/collector/business-pickups": "Entreprises", "/collector/lots": "Lots",
    "/business/offers": "Mes offres", "/business/coupons": "Coupons", "/business/pickups": "Collectes", "/business/eco-points": "Eco Points",
    "/factory/lots": "Lots", "/factory/orders": "Commandes", "/admin/pending": "Comptes en attente",
  },
  intro: {
    label: "Introduction", skip: "Passer", again: "Revoir l'intro",
    steps: ["Aslema. On est ravis de vous voir ici.", "Voici la Tunisie d'aujourd'hui.", "Ça peut changer.", "Voilà ce qu'on protège.", "Commencez par une bouteille."],
  },
  hero: { title: "Votre bouteille vide vaut quelque chose.", join: "Créer un compte", bottles: "Bouteilles en plastique", coins: "Coins", each: "{n} chacune", less: "Moins de bouteilles", more: "Plus de bouteilles" },
  fact: { title: "En 2026, 85 % des déchets ramassés sur les plages tunisiennes étaient du plastique.", source: "Source : Apal, juin 2026", photo: "Photo : une rivière à Jendouba" },
  story: [
    { title: "Déclarez-la.", text: "Dites ce que vous avez trié. Demandez une collecte chez vous, ou déposez le tout dans un point de collecte." },
    { title: "On la pèse.", text: "Le collecteur scanne votre QR code et saisit la quantité réelle. C'est la seule qui compte." },
    { title: "Recevez vos Coins.", text: "Ils arrivent aussitôt dans votre portefeuille, prêts à être dépensés." },
  ],
  spend: { title: "Dépensez vos Coins au coin de la rue.", text: "Un café, une réduction à la salle de sport ou une autre offre d'un commerce du quartier." },
  roles: {
    citizen: { name: "Citoyens", text: "Déclarez vos déchets, demandez une collecte et échangez vos Coins.", join: "Rejoindre comme citoyen" },
    collector: { name: "Collecteurs", text: "Acceptez les collectes près de vous et vendez des lots triés aux usines.", join: "Rejoindre comme collecteur" },
    business: { name: "Entreprises", text: "Faites collecter vos déchets chaque semaine et attirez de nouveaux clients.", join: "Rejoindre comme entreprise" },
    factory: { name: "Usines", text: "Commandez des matières triées et voyez d'où vient chaque lot.", join: "Rejoindre comme usine" },
  },
  end: { title: "Commencez par celle sur votre table." },
  footer: { about: "ReCoin est un projet web étudiant de Tasnim Ahmadi, Malak Abdelkhalek et Ayoub Ben Tili, Université TEK-UP, 2026/2027.", photos: "Photos :" },
  auth: {
    username: "Nom d'utilisateur", email: "E-mail", password: "Mot de passe", phone: "Téléphone (facultatif)", address: "Adresse (facultatif)", type: "Type de compte",
    loginTitle: "Connexion à ReCoin", loginSide: "Content de vous revoir. Qu'avez-vous vidé aujourd'hui ?", loginBusy: "Connexion…", noAccount: "Pas encore de compte ?",
    registerTitle: "Créez votre compte ReCoin", registerSide: "Un seul compte. Chaque bouteille compte.", registerBusy: "Création du compte…", hasAccount: "Vous avez déjà un compte ?",
    created: "Compte créé. Connectez-vous.", wrong: "Nom d'utilisateur ou mot de passe incorrect.", failed: "Une erreur est survenue. Réessayez.", offline: "Serveur injoignable. Vérifiez qu'il est démarré.",
    registerFailed: "L'inscription a échoué.", approval: "Un administrateur vérifie d'abord ce type de compte. Vous pouvez vous connecter, et vos outils s'ouvrent après validation.",
    citizen: "Citoyen", business: "Entreprise", collector: "Collecteur", factory: "Usine",
  },
};

const tn = {
  nav: { login: "ادخل", register: "اعمل كونت", logout: "اخرج", open: "حلّ المينو", close: "سكّر المينو", language: "اللغة", unread: "الإشعارات، {n} ما تقراوش" },
  links: {
    "/declare": "صرّح بالزبلة", "/pickups": "اللمّان", "/wallet": "الكوينز متاعي", "/offers": "العروض", "/map": "الخريطة",
    "/collector/pickups": "الطلبات", "/collector/validate": "سكاني وأكّد", "/collector/business-pickups": "المحلات", "/collector/lots": "اللوات",
    "/business/offers": "عروضي", "/business/coupons": "الكوبونات", "/business/pickups": "اللمّان", "/business/eco-points": "إيكو بوينتس",
    "/factory/lots": "اللوات", "/factory/orders": "الكوموندات", "/admin/pending": "كونتوات تستنّى",
  },
  intro: {
    label: "مقدّمة", skip: "تعدّى", again: "عاود تفرّج في المقدّمة",
    steps: ["عسلامة! فرحانين برشة بيك.", "هاذي تونس اليوم.", "تنجّم تتبدّل.", "هاذا اللي نحبّو نحميوه.", "ابدا بدبّوزة وحدة."],
  },
  hero: { title: "دبّوزتك الفارغة عندها قيمة.", join: "اعمل كونت", bottles: "دبابز بلاستيك", coins: "كوينز", each: "{n} للدبّوزة", less: "نقّص دبّوزة", more: "زيد دبّوزة" },
  fact: { title: "في 2026، 85% من الزبلة اللي تلمّت من شطوط تونس كانت بلاستيك.", source: "المصدر: Apal، جوان 2026", photo: "التصويرة: واد في جندوبة" },
  story: [
    { title: "صرّح بيها.", text: "قول شنوّة فرزت. اطلب شكون يجي ياخذها من الدار، ولا هزّها لنقطة تجميع." },
    { title: "نوزنوها.", text: "اللي يلمّ يسكاني الـ QR متاعك ويكتب الكمّية الصحيحة. هي برك اللي تتحسب." },
    { title: "خوذ الكوينز متاعك.", text: "يوصلولك طول للمحفظة، وتنجّم تصرفهم وقت اللي تحبّ." },
  ],
  spend: { title: "اصرف الكوينز متاعك في الحومة.", text: "قهوة، تخفيض في الصال، ولا أي عرض من المحلات اللي بحذاك." },
  roles: {
    citizen: { name: "المواطنين", text: "صرّح بالزبلة، اطلب شكون يلمّها، وبدّل الكوينز بعروض.", join: "ادخل كمواطن" },
    collector: { name: "اللي يلمّو", text: "اقبل الطلبات اللي قريبة ليك وبيع لوات مفروزة للمعامل.", join: "ادخل كلمّام" },
    business: { name: "المحلات", text: "خلّي زبلتك تتلمّ كل جمعة وجيب حرفاء جدد.", join: "ادخل كمحلّ" },
    factory: { name: "المعامل", text: "اطلب مواد مفروزة وشوف كل لو منين جا.", join: "ادخل كمعمل" },
  },
  end: { title: "ابدا باللي على طاولتك." },
  footer: { about: "ReCoin مشروع ويب متاع طلبة: تسنيم أحمدي، ملاك عبد الخالق وأيوب بن تيلي، جامعة ⁦TEK‑UP⁩، ⁦2026/2027⁩.", photos: "التصاور:" },
  auth: {
    username: "اسم المستخدم", email: "الإيميل", password: "كلمة السرّ", phone: "التليفون (كان تحبّ)", address: "العنوان (كان تحبّ)", type: "نوع الكونت",
    loginTitle: "ادخل لـ ReCoin", loginSide: "مرحبا بيك من جديد. شنوّة فرّغت اليوم؟", loginBusy: "قاعد يدخل…", noAccount: "ما عندكش كونت؟",
    registerTitle: "اعمل كونت في ReCoin", registerSide: "كونت واحد. وكل دبّوزة تتحسب.", registerBusy: "قاعد يتعمل الكونت…", hasAccount: "عندك كونت؟",
    created: "الكونت تعمل. ادخل توّا.", wrong: "الاسم ولا كلمة السرّ غالطين.", failed: "صارت مشكلة. عاود جرّب.", offline: "السرفور ما يجاوبش. ثبّت اللي هو يخدم.",
    registerFailed: "ما نجّمناش نعملو الكونت.", approval: "النوع هذا من الكونتوات يثبّت فيه أدمين قبل. تنجّم تدخل، والخدمات تتحلّ بعد ما يقبلوك.",
    citizen: "مواطن", business: "محلّ", collector: "لمّام", factory: "معمل",
  },
};

export const LANGUAGES = [
  { code: "en", label: "EN", name: "English", html: "en", dir: "ltr", texts: en },
  { code: "fr", label: "FR", name: "Français", html: "fr", dir: "ltr", texts: fr },
  { code: "tn", label: "تونسي", name: "Tounsi", html: "ar-TN", dir: "rtl", texts: tn },
];
