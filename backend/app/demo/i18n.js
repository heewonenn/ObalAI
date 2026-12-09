const LANG_STORAGE_KEY = "obalai.demo.lang";
const SUPPORTED_LANGS = new Set(["kk", "ru", "en"]);

const FALLBACK_SVG =
  "data:image/svg+xml;charset=UTF-8," +
  encodeURIComponent(
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 300" fill="none">
      <rect width="400" height="300" fill="#e8edda"/>
      <circle cx="200" cy="135" r="56" fill="#ddeb9b"/>
      <path d="M174 146c0-18 12-34 26-34s26 16 26 34c0 14-11 24-26 24s-26-10-26-24Z" fill="#244a31"/>
      <path d="M200 104c5-12 16-18 26-16-2 12-10 20-26 16Z" fill="#244a31"/>
      <text x="200" y="232" text-anchor="middle" font-family="Georgia, serif" font-size="22" fill="#244a31">ObalAi</text>
    </svg>`
  );

const TRANSLATIONS = {
  kk: {
    page_title: "ObalAi — Жергілікті тағамды құтқару маркетплейсі",
    nav_catalog: "Каталог",
    nav_buyer: "Кабинет",
    nav_seller: "Сатушыға",
    nav_admin: "Админ",
    nav_ai_assistant: "AI көмекші",
    nav_cart: "Себет ({count})",
    nav_sign_in: "Кіру",
    nav_sign_out: "Шығу",
    nav_menu_aria: "Негізгі мәзір",
    lang_switcher_aria: "Тілді таңдау",

    hero_eyebrow: "Азық-түлікті құтқару · Қазақстан",
    hero_title_1: "Жақсы тағамға",
    hero_title_em: "екінші мүмкіндік",
    hero_desc:
      "Мейрамхана, дәмхана, наубайхана және супермаркеттерден 70%-ға дейінгі жеңілдікпен балғын тағам алыңыз.",
    hero_cta_catalog: "Каталогты қарау",
    hero_cta_ai: "AI көмекшіден сұрау",
    hero_cta_seller: "Серіктес болу",
    hero_stat_1: "−70%-ға дейін жеңілдік",
    hero_stat_2: "Тікелей PostgreSQL каталогы",
    hero_stat_3: "Көп дүкенді себет",

    catalog_title: "Қолжетімді ұсыныстар",
    catalog_count: "{count} ұсыныс",
    category_catalog_title: "Өнімдер каталогы (санат бойынша)",
    category_catalog_all: "✨ Барлығы",
    catalog_search_placeholder: "Тағам, мейрамхана немесе сипаттама іздеу…",
    catalog_search_btn: "Іздеу",
    catalog_clear_aria: "Іздеуді тазалау",
    catalog_loading: "Каталог жүктелуде…",
    catalog_empty: "Қазір қолжетімді партиялар жоқ.",
    catalog_empty_filtered: "Сүзгі немесе іздеу бойынша нәтиже табылмады.",
    catalog_more: "Тағы көрсету",
    filter_all_venues: "Барлығы",
    filter_all_categories: "Барлық санаттар",
    filter_city: "Қала (барлығы)",
    filter_all_units: "Барлық бірлік",
    filter_max_price: "Макс. баға, ₸",
    filter_min_discount: "Жеңілдік",
    filter_discount_any: "Кез келген жеңілдік",
    filter_discount_20: "20%-дан жоғары",
    filter_discount_35: "35%-дан жоғары",
    filter_discount_50: "50%-дан жоғары",
    sort_expires_asc: "Мерзімі жақын",
    sort_price_asc: "Ең арзан",
    sort_price_desc: "Ең қымбат",
    sort_discount_desc: "Жеңілдігі жоғары",
    filter_apply: "Қолдану",
    filter_reset: "Тазарту",

    venue_restaurant: "Мейрамхана",
    venue_cafe: "Кафе",
    venue_bakery: "Наубайхана",
    venue_pastry: "Кондитерлік",
    venue_supermarket: "Супермаркет",
    venue_grocery: "Дүкен",

    unit_piece: "дана",
    unit_kg: "кг",
    unit_portion: "порция",

    role_buyer: "Сатып алушы",
    role_seller: "Сатушы",
    role_admin: "Әкімші",

    card_stock: "Қалдығы: {qty} {unit}",
    card_expires: "Дейін: {date}",
    card_hours_left: "{hours} сағ қалды",
    card_mins_left: "{mins} мин қалды",
    card_add_cart: "Себетке",
    card_details: "Толығырақ",
    card_compare: "Салыстыру",
    card_comparing: "Таңдалды",
    card_fav_add: "Таңдаулыларға қосу",
    card_fav_remove: "Таңдаулылардан өшіру",
    card_fav_login_hint: "Таңдаулыларға сақтау үшін сатып алушы ретінде кіріңіз.",
    card_seller_hint: "Сатып алу тек сатып алушы аккаунтына қолжетімді.",
    card_switch_buyer: "Сатып алушы болып кіру",

    ai_section_title_guest: "AI үздік таңдаулары",
    ai_section_sub_guest: "Жеңілдік пен жарамдылық мерзімі бойынша тірі AI рейтингі",
    ai_section_title_buyer: "Жеке AI ұсыныстары",
    ai_section_sub_progress: "Жекелендіру прогресі: {cur}/{req} әрекет — төменде қазіргі үздік ұсыныстар",
    ai_section_sub_ready: "TF-IDF моделі ({cur} нақты әрекет негізінде)",
    ai_section_refresh: "Жаңарту",
    ai_section_open_assistant: "AI көмекшіні ашу",
    ai_loading: "AI ұсыныстары есептелуде…",
    ai_empty: "Қазір AI ұсыныстары жоқ.",
    ai_score_badge: "AI · {score}",
    ai_lift_badge: "AI +{lift}",

    ai_modal_title: "ObalAi AI көмекшісі",
    ai_modal_subtitle: "Бюджетіңізді, тағам түрін немесе тілегіңізді жазыңыз — тірі PostgreSQL базасынан іріктеп беремін.",
    ai_modal_query_placeholder: "Мысалы: Мейрамханадан 2500 ₸ дейін кешкі ас жинап бер…",
    ai_modal_budget_placeholder: "Бюджет, ₸",
    ai_modal_venue_any: "Кез келген мекеме",
    ai_modal_send: "Сұрау",
    ai_modal_thinking: "PostgreSQL каталогын талдаудамын…",
    ai_modal_bundle_total: "Жиынтық бағасы",
    ai_modal_bundle_savings: "Үнемдеу",
    ai_modal_food_saved: "Құтқарылған тағам",
    ai_modal_add_bundle: "Барлығын себетке қосу ({count})",
    ai_modal_add_bundle_go: "Себетке қосып, рәсімдеу →",
    ai_modal_bundle_added: "{count} өнім себетке қосылды!",
    ai_modal_match: "Сәйкестік {pct}%",

    wsm_bar_selected: "Салыстыруға таңдалды: {count}",
    wsm_bar_compare: "WSM салыстыру",
    wsm_bar_clear: "Тазарту",
    wsm_bar_min_hint: "Кемінде 2 өнім таңдаңыз",
    wsm_modal_title: "WSM ақылды салыстыру",
    wsm_modal_subtitle: "Салмақтарды реттеп, баға, жеңілдік және балғындық бойынша үздік партияны табыңыз.",
    wsm_weight_discount: "Жеңілдік (%)",
    wsm_weight_freshness: "Балғындық (%)",
    wsm_weight_price: "Тиімді баға (%)",
    wsm_recalc: "Қайта есептеу",
    wsm_excluded_note: "Ескерту: қашықтық критерийі ({excluded}) қосылмаған; салмақтар автоматты нормаланады.",
    wsm_best_badge: "#1 Үздік таңдау",
    wsm_rank_badge: "#{rank} орын",
    wsm_score_label: "WSM ұпайы: {score}",
    wsm_loading: "WSM есептелуде…",

    detail_back: "Каталогқа оралу",
    detail_info_title: "Маңызды ақпарат",
    detail_no_desc: "Сипаттама көрсетілмеген.",
    detail_expiry: "Жарамдылық мерзімі: {date}",
    detail_stock: "Қолжетімді қалдық: {qty} {unit}",
    detail_policy: "Алып кету тегін. Жеткізу 500 ₸ (бір дүкеннен 3 000 ₸ бастап тегін). Төлем — алған кезде немесе Sandbox арқылы.",
    detail_savings: "Бірліктен үнем: {amount} ₸",
    detail_pickup_title: "Мекеме және мекенжай",
    detail_working_hours: "Жұмыс уақыты: {hours}",
    detail_phone: "Телефон: {phone}",
    detail_qty_label: "Саны",
    detail_add_cart: "Себетке қосу",
    detail_buy_now: "Бірден рәсімдеу →",

    checkout_title: "Себет және тапсырысты рәсімдеу",
    step_1: "1. Себет",
    step_2: "2. Рәсімдеу",
    step_3: "3. Растау",
    checkout_empty_title: "Себетіңіз әзірге бос",
    checkout_empty_desc: "Каталогтан немесе AI көмекшіден өнімдерді таңдап, себетке қосыңыз.",
    checkout_go_catalog: "Каталогқа өту",
    checkout_step_items: "01 / Себеттегі өнімдер (бірнеше дүкеннен жинауға болады)",
    checkout_items_title: "Дүкендер бойынша таңдалған партиялар",
    checkout_clear: "Себетті тазарту",
    checkout_store_subtotal: "Дүкен бойынша аралық сома:",
    checkout_store_delivery: "Жеткізу:",
    checkout_delivery_free: "Тегін",
    checkout_free_delivery_hint: "Тегін жеткізу үшін осы дүкеннен тағы {amount} ₸ қосыңыз",
    checkout_remove: "Өшіру",
    checkout_step_fulfill: "02 / Алу тәсілі және байланыс",
    checkout_pickup_title: "Алып кету · Тегін",
    checkout_pickup_desc: "Мекемеден өзіңіз барып аласыз",
    checkout_delivery_title: "Жеткізу · 500 ₸ / дүкен",
    checkout_delivery_desc: "Бір дүкеннен 3 000 ₸ бастап жеткізу тегін",
    checkout_pickup_locations: "Алып кету мекенжайлары",
    checkout_delivery_address: "Жеткізу мекенжайы",
    checkout_delivery_address_ph: "Мысалы: Алматы, Абай даңғылы, 15, 24-пәтер",
    checkout_delivery_phone: "Байланыс телефоны",
    checkout_delivery_phone_ph: "+7 777 123 45 67",
    checkout_step_payment: "03 / Төлем тәсілі",
    checkout_pay_pickup_title: "Алып кету / жеткізу кезінде төлеу",
    checkout_pay_pickup_desc: "Қолма-қол немесе мекеме терминалы арқылы",
    checkout_pay_card_title: "Банктік карта",
    checkout_pay_card_desc: "Тестілік режимде онлайн төлем (нақты ақша алынбайды)",
    checkout_pay_kaspi_title: "Kaspi QR",
    checkout_pay_kaspi_desc: "Тестілік режимде QR төлемі (нақты аударым жасалмайды)",
    sandbox_badge: "Тест / Sandbox",
    sandbox_card_fill: "Тест картасын толтыру",
    sandbox_card_number: "Карта нөмірі",
    sandbox_card_expiry: "Мерзімі (MM/YY)",
    sandbox_card_cvc: "CVC",
    sandbox_card_notice: "Тестілік Sandbox режимі: карта Luhn алгоритмімен тексеріледі, нақты төлем алынбайды.",
    sandbox_kaspi_notice: "Тестілік Kaspi QR (Sandbox): растаған соң тапсырыс бірден «paid_sandbox» күйіне өтеді.",
    checkout_summary_title: "Тапсырыс қорытындысы",
    checkout_sum_stores: "Мекемелер саны:",
    checkout_sum_original: "Бастапқы баға:",
    checkout_sum_savings: "Сіздің үнеміңіз:",
    checkout_sum_delivery: "Жеткізу ақысы:",
    checkout_sum_total: "Барлығы:",
    checkout_confirm_btn: "Тапсырысты растау →",
    checkout_submitting: "Тапсырыс рәсімделуде…",
    checkout_auth_guest: "Тапсырысты растау үшін сатып алушы ретінде кіріңіз немесе тіркеліңіз. Себетіңіз сақталады.",
    checkout_auth_seller: "Сіз сатушы немесе әкімші аккаунтымен кірдіңіз. Тапсырыс беру үшін сатып алушы аккаунтына ауысыңыз — себет сақталады.",
    checkout_login_btn: "Кіру (себет сақталады)",
    checkout_register_btn: "Сатып алушы болып тіркелу",
    checkout_need_address: "Жеткізу мекенжайын енгізіңіз.",
    checkout_invalid_card: "Карта деректерін дұрыс толтырыңыз (тест картасын пайдалануға болады).",
    checkout_added_msg: "«{name}» себетке қосылды.",

    confirm_title: "Тапсырысыңыз сәтті рәсімделді!",
    confirm_subtitle: "Барлығы {count} тапсырыс құрылды. Төмендегі алу кодтарын мекемеде көрсетіңіз.",
    confirm_partial_errors: "Кейбір дүкендер бойынша ескертулер:",
    confirm_grand_total: "Жалпы сома: {amount} ₸",
    confirm_delivery_fee: "Жеткізу: {amount} ₸",
    confirm_savings: "Үнем: {amount} ₸",
    confirm_payment_ref: "Төлем нөмірі: {ref}",
    confirm_to_orders: "Менің тапсырыстарым",
    confirm_to_catalog: "Каталогқа оралу",

    buyer_title: "Сатып алушы кабинеті",
    buyer_subtitle: "Тапсырыстарыңызды бақылаңыз, таңдаулыларды сақтаңыз және профиліңізді басқарыңыз.",
    buyer_tab_orders: "Менің тапсырыстарым",
    buyer_tab_favorites: "Таңдаулылар",
    buyer_tab_profile: "Профиль",
    buyer_orders_empty: "Сізде әзірге тапсырыстар жоқ.",
    buyer_orders_loading: "Тапсырыстар жүктелуде…",
    buyer_order_qr_show: "QR кодын көрсету",
    buyer_order_qr_hide: "QR жасыру",
    buyer_order_cancel: "Тапсырыстан бас тарту",
    buyer_order_cancel_confirm: "№{code} тапсырысынан бас тартқыңыз келе ме? Қалдық қайтадан каталогқа қайтарылады.",
    buyer_order_cancelled: "Тапсырыс сәтті жойылды.",
    buyer_favs_empty: "Таңдаулылар тізімі бос. Каталогтағы өнімдердегі ♡ батырмасын басыңыз.",
    buyer_favs_unavailable: "Қазір қолжетімсіз",
    buyer_profile_heading: "Жеке деректер",
    buyer_profile_name: "Аты-жөні",
    buyer_profile_phone: "Телефон",
    buyer_profile_address: "Әдепкі жеткізу мекенжайы",
    buyer_profile_save: "Профильді сақтау",
    buyer_profile_saved: "Профиль сәтті жаңартылды.",
    buyer_pw_heading: "Құпиясөзді өзгерту",
    buyer_pw_current: "Ағымдағы құпиясөз",
    buyer_pw_new: "Жаңа құпиясөз (кемінде 8 таңба)",
    buyer_pw_confirm: "Жаңа құпиясөзді растаңыз",
    buyer_pw_save: "Құпиясөзді жаңарту",
    buyer_pw_mismatch: "Жаңа құпиясөздер сәйкес келмейді.",
    buyer_pw_saved: "Құпиясөз сәтті өзгертілді.",

    seller_title: "Сатушы кабинеті",
    seller_subtitle: "Мекемеңізді басқарыңыз, фотосуретпен партиялар жариялаңыз, AI баға кеңестерін қолданыңыз және тапсырыстарды өңдеңіз.",
    seller_gate_title: "Сатушы аккаунты қажет",
    seller_gate_guest: "Мекеме ашып, партия жариялау үшін сатушы ретінде кіріңіз немесе тіркеліңіз.",
    seller_gate_wrong_role: "Бұл бөлім тек сатушы аккаунттарына арналған.",
    seller_register_btn: "Сатушы болып тіркелу",
    seller_store_step: "01 / Мекеме профилі",
    seller_store_heading: "Сіздің мекеме",
    seller_store_edit: "Өзгерту",
    seller_store_cancel_edit: "Болдырмау",
    seller_store_name: "Мекеме атауы",
    seller_store_type: "Мекеме түрі",
    seller_store_city: "Қала",
    seller_store_address: "Мекенжай",
    seller_store_phone: "Телефон",
    seller_store_hours: "Жұмыс уақыты",
    seller_store_desc: "Сипаттама",
    seller_store_active: "Мекеме белсенді (каталогта көрінеді)",
    seller_store_save: "Мекемені сақтау",
    seller_store_saved: "Мекеме деректері сақталды.",
    seller_ai_step: "AI / Сатушы кеңесшісі",
    seller_ai_heading: "AI баға және сұраныс талдауы",
    seller_ai_apply: "AI бағасын қолдану ({price} ₸)",
    seller_ai_applied: "«{name}» бағасы {price} ₸ болып жаңартылды!",
    seller_ai_optimal: "Баға оңтайлы",
    seller_ai_risk_high: "Жоғары тәуекел",
    seller_ai_risk_medium: "Орташа тәуекел",
    seller_ai_risk_low: "Төмен тәуекел",
    seller_batch_step: "02 / Жаңа партия",
    seller_batch_heading: "Партия жариялау",
    seller_batch_need_store: "Партия жариялау үшін алдымен мекемеңізді қосыңыз.",
    seller_batch_inactive_store: "Партия жариялау үшін мекемеңізді белсенді күйге қосыңыз.",
    seller_batch_name: "Өнім атауы",
    seller_batch_category: "Санат",
    seller_batch_unit: "Өлшем бірлігі",
    seller_batch_desc: "Сипаттама",
    seller_batch_qty: "Саны",
    seller_batch_reg_price: "Бастапқы баға, ₸",
    seller_batch_disc_price: "Жеңілдік бағасы, ₸",
    seller_batch_expires: "Жарамдылық мерзімі",
    seller_batch_photo: "Өнім фотосы (JPEG/PNG/WebP ≤ 5MB)",
    seller_batch_photo_url: "Немесе фото сілтемесі (/static/... немесе https://...)",
    seller_batch_uploading: "Фото жүктелуде…",
    seller_batch_uploaded: "Фото сәтті жүктелді!",
    seller_batch_publish: "Партияны жариялау",
    seller_batch_published: "«{name}» каталогта жарияланды.",
    seller_batch_view_catalog: "Каталогта көру →",
    seller_batches_step: "03 / Менің партияларым",
    seller_batches_heading: "Жарияланған партиялар",
    seller_batches_empty: "Әзірге жарияланған партиялар жоқ.",
    seller_batch_expiring_soon: "Мерзімі жақын (< 8 сағ)",
    seller_batch_edit: "Өңдеу",
    seller_batch_pause: "Тоқтата тұру",
    seller_batch_resume: "Қайта қосу",
    seller_batch_delete: "Жою",
    seller_batch_delete_confirm: "«{name}» партиясын жойғыңыз келе ме? Тапсырыстары бар партия мұрағатталады.",
    seller_batch_edit_title: "Партияны өңдеу",
    seller_batch_save_changes: "Өзгерістерді сақтау",
    seller_orders_step: "04 / Тапсырыстар",
    seller_orders_heading: "Мекеме тапсырыстары",
    seller_orders_empty: "Бұл күйде тапсырыстар жоқ.",
    seller_order_accept: "Қабылдау",
    seller_order_reject: "Бас тарту",
    seller_order_ready: "Дайын",
    seller_order_complete: "Аяқтау",
    seller_order_buyer: "Сатып алушы: {buyer}",
    seller_order_updated: "№{code} тапсырысының күйі жаңартылды: {status}.",

    admin_title: "Әкімші панелі",
    admin_subtitle: "Платформаның нақты PostgreSQL көрсеткіштері және модерация.",
    admin_kpi_users: "Пайдаланушылар",
    admin_kpi_stores: "Мекемелер",
    admin_kpi_batches: "Белсенді партиялар",
    admin_kpi_orders: "Барлық тапсырыстар",
    admin_kpi_gmv: "Жалпы айналым (GMV)",
    admin_kpi_savings: "Сатып алушылар үнемі",
    admin_tab_users: "Пайдаланушылар",
    admin_tab_stores: "Мекемелер",
    admin_tab_batches: "Партиялар",
    admin_tab_orders: "Тапсырыстар",
    admin_ban: "Бұғаттау",
    admin_unban: "Қалпына келтіру",
    admin_deactivate: "Өшіру",
    admin_activate: "Қосу",
    admin_remove: "Жою",
    admin_active: "Белсенді",
    admin_inactive: "Өшірулі",
    admin_confirm_ban: "«{email}» аккаунтын бұғаттағыңыз келе ме?",
    admin_confirm_unban: "«{email}» аккаунтын қайта белсендіргіңіз келе ме?",
    admin_confirm_store_off: "«{name}» мекемесін өшіргіңіз келе ме?",
    admin_confirm_store_on: "«{name}» мекемесін белсендіргіңіз келе ме?",
    admin_confirm_batch_del: "«{name}» партиясын платформадан жойғыңыз келе ме?",
    admin_col_user: "Пайдаланушы",
    admin_col_role: "Рөл",
    admin_col_phone: "Телефон",
    admin_col_status: "Күйі",
    admin_col_created: "Тіркелген",
    admin_col_actions: "Әрекет",
    admin_col_store: "Мекеме",
    admin_col_type: "Түрі",
    admin_col_city: "Қала",
    admin_col_owner: "Иесі",
    admin_col_batches: "Партиялар",
    admin_col_product: "Өнім",
    admin_col_price: "Бағасы",
    admin_col_stock: "Қалдық",
    admin_col_order: "Тапсырыс",
    admin_col_buyer: "Сатып алушы",
    admin_col_fulfillment: "Алу / Төлем",
    admin_col_total: "Сома",

    auth_login_title: "Жүйеге кіру",
    auth_register_title: "Тіркелу",
    auth_email: "Электрондық пошта",
    auth_password: "Құпиясөз",
    auth_confirm_password: "Құпиясөзді растаңыз",
    auth_full_name: "Аты-жөні",
    auth_phone: "Телефон",
    auth_role_legend: "Аккаунт түрі",
    auth_seller_store_legend: "Мекеме туралы (міндетті емес — бірден дүкен ашу)",
    auth_login_btn: "Кіру",
    auth_register_btn: "Аккаунт ашу",
    auth_switch_to_register: "Тіркелгіңіз жоқ па? Аккаунт ашу",
    auth_switch_to_login: "Аккаунтым бар — Кіру",
    auth_pw_mismatch: "Құпиясөздер сәйкес келмейді.",

    status_reserved: "Брондалған",
    status_accepted: "Қабылданған",
    status_rejected: "Қабылданбаған",
    status_ready: "Дайын",
    status_completed: "Аяқталған",
    status_cancelled: "Бас тартылған",
    status_expired: "Мерзімі өткен",

    batch_status_active: "Белсенді",
    batch_status_paused: "Тоқтатылған",
    batch_status_sold_out: "Сатылып кеткен",
    batch_status_expired: "Мерзімі өткен",

    pay_method_pay_on_pickup: "Орнында төлеу",
    pay_method_pay_at_pickup: "Орнында төлеу",
    pay_method_card_sandbox: "Карта (Sandbox)",
    pay_method_kaspi_qr_sandbox: "Kaspi QR (Sandbox)",

    pay_status_unpaid: "Алу кезінде төленеді",
    pay_status_paid: "Төленген",
    pay_status_paid_sandbox: "Төленді (Sandbox)",
    pay_status_refunded: "Қайтарылды",

    fulfill_pickup: "Алып кету",
    fulfill_delivery: "Жеткізу",

    confirm_dialog_title: "Әрекетті растаңыз",
    confirm_dialog_cancel: "Болдырмау",
    confirm_dialog_ok: "Растау",
    close_aria: "Жабу",
    footer_text: "ObalAi — азық-түлік ысырабын азайтуға арналған ақылды маркетплейс.",

    err_network: "Байланыс үзілді. Қайта көріңіз.",
    err_invalid_creds: "Email немесе құпиясөз қате.",
    err_email_exists: "Бұл email тіркелген. Жүйеге кіріңіз.",
    err_deactivated: "Бұл аккаунт өшірілген.",
    err_forbidden: "Бұл әрекетке рұқсатыңыз жоқ.",
    err_validation: "Енгізілген деректерді тексеріңіз.",
    err_generic: "Сұрау орындалмады. Қайта көріңіз.",
    err_session_expired: "Сеанстың уақыты аяқталды. Қайта кіріңіз.",
    err_future_expiry: "Жарамдылық мерзімі болашақ уақытты көрсетуі керек.",
    err_discount_gt_reg: "Жеңілдік бағасы бастапқы бағадан аспауы керек.",
    err_file_too_big: "Сурет көлемі 5 MB-тан аспауы керек.",
  },

  ru: {
    page_title: "ObalAi — Маркетплейс спасения еды",
    nav_catalog: "Каталог",
    nav_buyer: "Кабинет",
    nav_seller: "Продавцу",
    nav_admin: "Админ",
    nav_ai_assistant: "AI-помощник",
    nav_cart: "Корзина ({count})",
    nav_sign_in: "Войти",
    nav_sign_out: "Выйти",
    nav_menu_aria: "Основное меню",
    lang_switcher_aria: "Выбор языка",

    hero_eyebrow: "Спасение еды · Казахстан",
    hero_title_1: "Второй шанс",
    hero_title_em: "для хорошей еды",
    hero_desc:
      "Свежие блюда и продукты из ресторанов, кафе, пекарен и супермаркетов со скидкой до 70%.",
    hero_cta_catalog: "Смотреть каталог",
    hero_cta_ai: "Спросить AI-помощника",
    hero_cta_seller: "Подключить заведение",
    hero_stat_1: "Скидки до −70%",
    hero_stat_2: "Живые данные PostgreSQL",
    hero_stat_3: "Мульти-магазинная корзина",

    catalog_title: "Доступные предложения",
    catalog_count: "{count} предложений",
    category_catalog_title: "Каталог по категориям",
    category_catalog_all: "✨ Все",
    catalog_search_placeholder: "Поиск блюда, ресторана или описания…",
    catalog_search_btn: "Найти",
    catalog_clear_aria: "Очистить поиск",
    catalog_loading: "Загружаем каталог…",
    catalog_empty: "Сейчас нет доступных партий.",
    catalog_empty_filtered: "По вашему запросу и фильтрам ничего не найдено.",
    catalog_more: "Показать ещё",
    filter_all_venues: "Все",
    filter_all_categories: "Все категории",
    filter_city: "Город (все)",
    filter_all_units: "Любая единица",
    filter_max_price: "Макс. цена, ₸",
    filter_min_discount: "Скидка",
    filter_discount_any: "Любая скидка",
    filter_discount_20: "От 20%",
    filter_discount_35: "От 35%",
    filter_discount_50: "От 50%",
    sort_expires_asc: "Скоро истекают",
    sort_price_asc: "Сначала дешевле",
    sort_price_desc: "Сначала дороже",
    sort_discount_desc: "Максимальная скидка",
    filter_apply: "Применить",
    filter_reset: "Сбросить",

    venue_restaurant: "Ресторан",
    venue_cafe: "Кафе",
    venue_bakery: "Пекарня",
    venue_pastry: "Кондитерская",
    venue_supermarket: "Супермаркет",
    venue_grocery: "Магазин",

    unit_piece: "шт",
    unit_kg: "кг",
    unit_portion: "порция",

    role_buyer: "Покупатель",
    role_seller: "Продавец",
    role_admin: "Администратор",

    card_stock: "Осталось: {qty} {unit}",
    card_expires: "Годен до: {date}",
    card_hours_left: "Осталось {hours} ч",
    card_mins_left: "Осталось {mins} мин",
    card_add_cart: "В корзину",
    card_details: "Подробнее",
    card_compare: "Сравнить",
    card_comparing: "В сравнении",
    card_fav_add: "Добавить в избранное",
    card_fav_remove: "Удалить из избранного",
    card_fav_login_hint: "Войдите как покупатель, чтобы сохранять избранное.",
    card_seller_hint: "Заказы доступны только для аккаунта покупателя.",
    card_switch_buyer: "Войти как покупатель",

    ai_section_title_guest: "AI-подборка лучших предложений",
    ai_section_sub_guest: "Живой AI-рейтинг по выгоде и срочности спасения еды",
    ai_section_title_buyer: "Персональные AI-рекомендации",
    ai_section_sub_progress: "Прогресс персонализации: {cur}/{req} действий — пока показываем лучшие предложения",
    ai_section_sub_ready: "Персональная TF-IDF модель ({cur} реальных действий)",
    ai_section_refresh: "Обновить",
    ai_section_open_assistant: "Открыть AI-помощник",
    ai_loading: "AI рассчитывает рекомендации…",
    ai_empty: "Пока нет рекомендаций AI.",
    ai_score_badge: "AI · {score}",
    ai_lift_badge: "AI +{lift}",

    ai_modal_title: "AI-помощник ObalAi",
    ai_modal_subtitle: "Опишите бюджет, тип заведения или желаемый ужин — подберу живые партии из PostgreSQL.",
    ai_modal_query_placeholder: "Например: Собери ужин из ресторана до 2500 ₸…",
    ai_modal_budget_placeholder: "Бюджет, ₸",
    ai_modal_venue_any: "Любое заведение",
    ai_modal_send: "Подобрать",
    ai_modal_thinking: "Анализирую живой каталог PostgreSQL…",
    ai_modal_bundle_total: "Итого за подборку",
    ai_modal_bundle_savings: "Экономия",
    ai_modal_food_saved: "Спасённая еда",
    ai_modal_add_bundle: "Добавить всё в корзину ({count})",
    ai_modal_add_bundle_go: "В корзину и оформить →",
    ai_modal_bundle_added: "Добавлено в корзину: {count} поз.!",
    ai_modal_match: "Совпадение {pct}%",

    wsm_bar_selected: "Выбрано для сравнения: {count}",
    wsm_bar_compare: "Сравнить (WSM)",
    wsm_bar_clear: "Очистить",
    wsm_bar_min_hint: "Выберите минимум 2 товара",
    wsm_modal_title: "Умное сравнение WSM",
    wsm_modal_subtitle: "Настройте веса критериев, чтобы найти самое выгодное предложение.",
    wsm_weight_discount: "Скидка (%)",
    wsm_weight_freshness: "Свежесть (%)",
    wsm_weight_price: "Низкая цена (%)",
    wsm_recalc: "Пересчитать",
    wsm_excluded_note: "Примечание: критерий расстояния ({excluded}) исключён; веса нормализуются автоматически.",
    wsm_best_badge: "#1 Лучший выбор",
    wsm_rank_badge: "Место #{rank}",
    wsm_score_label: "Оценка WSM: {score}",
    wsm_loading: "Считаем рейтинг WSM…",

    detail_back: "Назад в каталог",
    detail_info_title: "Важная информация",
    detail_no_desc: "Описание не указано.",
    detail_expiry: "Срок годности: {date}",
    detail_stock: "Доступный остаток: {qty} {unit}",
    detail_policy: "Самовывоз бесплатно. Доставка 500 ₸ (бесплатно от 3 000 ₸ на заведение). Оплата при получении или в Sandbox.",
    detail_savings: "Экономия за единицу: {amount} ₸",
    detail_pickup_title: "Заведение и адрес",
    detail_working_hours: "Режим работы: {hours}",
    detail_phone: "Телефон: {phone}",
    detail_qty_label: "Количество",
    detail_add_cart: "Добавить в корзину",
    detail_buy_now: "Оформить сразу →",

    checkout_title: "Корзина и оформление заказа",
    step_1: "1. Корзина",
    step_2: "2. Оформление",
    step_3: "3. Подтверждение",
    checkout_empty_title: "Корзина пока пуста",
    checkout_empty_desc: "Добавьте блюда из каталога или соберите набор через AI-помощника.",
    checkout_go_catalog: "Перейти в каталог",
    checkout_step_items: "01 / Состав корзины (можно добавлять из разных заведений)",
    checkout_items_title: "Выбранные партии по заведениям",
    checkout_clear: "Очистить корзину",
    checkout_store_subtotal: "Сумма по заведению:",
    checkout_store_delivery: "Доставка:",
    checkout_delivery_free: "Бесплатно",
    checkout_free_delivery_hint: "Добавьте ещё на {amount} ₸ из этого заведения для бесплатной доставки",
    checkout_remove: "Удалить",
    checkout_step_fulfill: "02 / Способ получения и контакты",
    checkout_pickup_title: "Самовывоз · Бесплатно",
    checkout_pickup_desc: "Забираете заказ самостоятельно в заведении",
    checkout_delivery_title: "Доставка · 500 ₸ / заведение",
    checkout_delivery_desc: "Бесплатно при заказе от 3 000 ₸ из одного заведения",
    checkout_pickup_locations: "Адреса самовывоза",
    checkout_delivery_address: "Адрес доставки",
    checkout_delivery_address_ph: "Например: Алматы, пр. Абая 15, кв. 24",
    checkout_delivery_phone: "Контактный телефон",
    checkout_delivery_phone_ph: "+7 777 123 45 67",
    checkout_step_payment: "03 / Способ оплаты",
    checkout_pay_pickup_title: "Оплата при получении",
    checkout_pay_pickup_desc: "Наличными или картой при выдаче заказа",
    checkout_pay_card_title: "Банковская карта",
    checkout_pay_card_desc: "Тестовый онлайн-платёж (деньги не списываются)",
    checkout_pay_kaspi_title: "Kaspi QR",
    checkout_pay_kaspi_desc: "Тестовая оплата по QR (реальный перевод не выполняется)",
    sandbox_badge: "Тест / Sandbox",
    sandbox_card_fill: "Заполнить тест-карту",
    sandbox_card_number: "Номер карты",
    sandbox_card_expiry: "Срок (MM/YY)",
    sandbox_card_cvc: "CVC",
    sandbox_card_notice: "Тестовый режим Sandbox: проверка номера по Luhn, реального списания нет.",
    sandbox_kaspi_notice: "Тестовый Kaspi QR (Sandbox): после подтверждения заказ получит статус «paid_sandbox».",
    checkout_summary_title: "Итого по заказу",
    checkout_sum_stores: "Заведений в заказе:",
    checkout_sum_original: "Обычная цена:",
    checkout_sum_savings: "Ваша экономия:",
    checkout_sum_delivery: "Доставка:",
    checkout_sum_total: "К оплате:",
    checkout_confirm_btn: "Подтвердить заказ →",
    checkout_submitting: "Оформляем заказы…",
    checkout_auth_guest: "Войдите или зарегистрируйтесь как покупатель для оформления. Корзина сохранится.",
    checkout_auth_seller: "Вы вошли как продавец или админ. Переключитесь на аккаунт покупателя — корзина сохранится.",
    checkout_login_btn: "Войти (корзина сохранится)",
    checkout_register_btn: "Регистрация покупателя",
    checkout_need_address: "Укажите адрес доставки.",
    checkout_invalid_card: "Проверьте данные карты (можно нажать «Заполнить тест-карту»).",
    checkout_added_msg: "«{name}» добавлено в корзину.",

    confirm_title: "Заказ успешно оформлен!",
    confirm_subtitle: "Создано заказов: {count}. Покажите код получения в заведении.",
    confirm_partial_errors: "Некоторые позиции не удалось оформить:",
    confirm_grand_total: "Итого: {amount} ₸",
    confirm_delivery_fee: "Доставка: {amount} ₸",
    confirm_savings: "Экономия: {amount} ₸",
    confirm_payment_ref: "Код оплаты: {ref}",
    confirm_to_orders: "Мои заказы",
    confirm_to_catalog: "Вернуться в каталог",

    buyer_title: "Кабинет покупателя",
    buyer_subtitle: "Отслеживайте заказы, управляйте избранным и настройками профиля.",
    buyer_tab_orders: "Мои заказы",
    buyer_tab_favorites: "Избранное",
    buyer_tab_profile: "Профиль",
    buyer_orders_empty: "У вас пока нет заказов.",
    buyer_orders_loading: "Загружаем заказы…",
    buyer_order_qr_show: "Показать QR",
    buyer_order_qr_hide: "Скрыть QR",
    buyer_order_cancel: "Отменить заказ",
    buyer_order_cancel_confirm: "Отменить заказ №{code}? Товары вернутся в наличие в каталог.",
    buyer_order_cancelled: "Заказ успешно отменён.",
    buyer_favs_empty: "В избранном пока пусто. Нажмите ♡ на карточке любого блюда.",
    buyer_favs_unavailable: "Сейчас недоступно",
    buyer_profile_heading: "Личные данные",
    buyer_profile_name: "Имя и фамилия",
    buyer_profile_phone: "Телефон",
    buyer_profile_address: "Адрес доставки по умолчанию",
    buyer_profile_save: "Сохранить профиль",
    buyer_profile_saved: "Профиль успешно обновлён.",
    buyer_pw_heading: "Смена пароля",
    buyer_pw_current: "Текущий пароль",
    buyer_pw_new: "Новый пароль (минимум 8 символов)",
    buyer_pw_confirm: "Подтвердите новый пароль",
    buyer_pw_save: "Обновить пароль",
    buyer_pw_mismatch: "Новые пароли не совпадают.",
    buyer_pw_saved: "Пароль успешно изменён.",

    seller_title: "Кабинет продавца",
    seller_subtitle: "Управляйте заведением, публикуйте партии с фото, применяйте AI-рекомендации по цене и обрабатывайте заказы.",
    seller_gate_title: "Нужен аккаунт продавца",
    seller_gate_guest: "Войдите или зарегистрируйтесь как продавец, чтобы подключить заведение и публиковать партии.",
    seller_gate_wrong_role: "Этот раздел доступен только продавцам.",
    seller_register_btn: "Стать продавцом",
    seller_store_step: "01 / Профиль заведения",
    seller_store_heading: "Ваше заведение",
    seller_store_edit: "Редактировать",
    seller_store_cancel_edit: "Отмена",
    seller_store_name: "Название заведения",
    seller_store_type: "Тип заведения",
    seller_store_city: "Город",
    seller_store_address: "Адрес",
    seller_store_phone: "Телефон",
    seller_store_hours: "Часы работы",
    seller_store_desc: "Описание",
    seller_store_active: "Заведение активно (показывается в каталоге)",
    seller_store_save: "Сохранить заведение",
    seller_store_saved: "Профиль заведения сохранён.",
    seller_ai_step: "AI / Советник продавца",
    seller_ai_heading: "AI-аналитика цен и сроков",
    seller_ai_apply: "Применить AI-цену ({price} ₸)",
    seller_ai_applied: "Цена «{name}» обновлена до {price} ₸!",
    seller_ai_optimal: "Цена оптимальна",
    seller_ai_risk_high: "Высокий риск",
    seller_ai_risk_medium: "Средний риск",
    seller_ai_risk_low: "Низкий риск",
    seller_batch_step: "02 / Новая партия",
    seller_batch_heading: "Опубликовать партию",
    seller_batch_need_store: "Сначала создайте профиль заведения, чтобы публиковать партии.",
    seller_batch_inactive_store: "Активируйте заведение, чтобы публиковать новые партии.",
    seller_batch_name: "Название блюда / продукта",
    seller_batch_category: "Категория",
    seller_batch_unit: "Единица измерения",
    seller_batch_desc: "Описание",
    seller_batch_qty: "Количество",
    seller_batch_reg_price: "Обычная цена, ₸",
    seller_batch_disc_price: "Цена со скидкой, ₸",
    seller_batch_expires: "Годен до",
    seller_batch_photo: "Фото товара (JPEG/PNG/WebP ≤ 5 МБ)",
    seller_batch_photo_url: "Или ссылка на фото (/static/... или https://...)",
    seller_batch_uploading: "Загружаем фото…",
    seller_batch_uploaded: "Фото загружено!",
    seller_batch_publish: "Опубликовать партию",
    seller_batch_published: "«{name}» опубликовано в каталоге.",
    seller_batch_view_catalog: "Смотреть в каталоге →",
    seller_batches_step: "03 / Мои партии",
    seller_batches_heading: "Опубликованные партии",
    seller_batches_empty: "Вы ещё не опубликовали ни одной партии.",
    seller_batch_expiring_soon: "Скоро истечёт (< 8 ч)",
    seller_batch_edit: "Изменить",
    seller_batch_pause: "Пауза",
    seller_batch_resume: "Возобновить",
    seller_batch_delete: "Удалить",
    seller_batch_delete_confirm: "Удалить партию «{name}»? Если по ней уже были заказы, она будет архивирована.",
    seller_batch_edit_title: "Редактирование партии",
    seller_batch_save_changes: "Сохранить изменения",
    seller_orders_step: "04 / Заказы",
    seller_orders_heading: "Входящие заказы",
    seller_orders_empty: "В этом статусе заказов нет.",
    seller_order_accept: "Принять",
    seller_order_reject: "Отклонить",
    seller_order_ready: "Готов",
    seller_order_complete: "Завершить",
    seller_order_buyer: "Покупатель: {buyer}",
    seller_order_updated: "Статус заказа №{code} обновлён: {status}.",

    admin_title: "Панель администратора",
    admin_subtitle: "Живая аналитика PostgreSQL и модерация платформы.",
    admin_kpi_users: "Пользователи",
    admin_kpi_stores: "Заведения",
    admin_kpi_batches: "Активные партии",
    admin_kpi_orders: "Всего заказов",
    admin_kpi_gmv: "Оборот (GMV)",
    admin_kpi_savings: "Экономия клиентов",
    admin_tab_users: "Пользователи",
    admin_tab_stores: "Заведения",
    admin_tab_batches: "Партии",
    admin_tab_orders: "Заказы",
    admin_ban: "Заблокировать",
    admin_unban: "Разблокировать",
    admin_deactivate: "Отключить",
    admin_activate: "Включить",
    admin_remove: "Удалить",
    admin_active: "Активен",
    admin_inactive: "Отключён",
    admin_confirm_ban: "Заблокировать аккаунт «{email}»?",
    admin_confirm_unban: "Разблокировать аккаунт «{email}»?",
    admin_confirm_store_off: "Отключить заведение «{name}»?",
    admin_confirm_store_on: "Активировать заведение «{name}»?",
    admin_confirm_batch_del: "Удалить партию «{name}» с платформы?",
    admin_col_user: "Пользователь",
    admin_col_role: "Роль",
    admin_col_phone: "Телефон",
    admin_col_status: "Статус",
    admin_col_created: "Создан",
    admin_col_actions: "Действия",
    admin_col_store: "Заведение",
    admin_col_type: "Тип",
    admin_col_city: "Город",
    admin_col_owner: "Владелец",
    admin_col_batches: "Партий",
    admin_col_product: "Товар",
    admin_col_price: "Цена",
    admin_col_stock: "Остаток",
    admin_col_order: "Заказ",
    admin_col_buyer: "Покупатель",
    admin_col_fulfillment: "Получение / Оплата",
    admin_col_total: "Сумма",

    auth_login_title: "Вход в ObalAi",
    auth_register_title: "Регистрация",
    auth_email: "Электронная почта",
    auth_password: "Пароль",
    auth_confirm_password: "Подтвердите пароль",
    auth_full_name: "Имя и фамилия",
    auth_phone: "Телефон",
    auth_role_legend: "Тип аккаунта",
    auth_seller_store_legend: "Данные заведения (опционально — можно создать сразу)",
    auth_login_btn: "Войти",
    auth_register_btn: "Создать аккаунт",
    auth_switch_to_register: "Нет аккаунта? Зарегистрироваться",
    auth_switch_to_login: "Уже есть аккаунт — Войти",
    auth_pw_mismatch: "Пароли не совпадают.",

    status_reserved: "Забронирован",
    status_accepted: "Принят",
    status_rejected: "Отклонён",
    status_ready: "Готов к выдаче",
    status_completed: "Выполнен",
    status_cancelled: "Отменён",
    status_expired: "Истёк",

    batch_status_active: "Активна",
    batch_status_paused: "На паузе",
    batch_status_sold_out: "Распродана",
    batch_status_expired: "Истекла",

    pay_method_pay_on_pickup: "При получении",
    pay_method_pay_at_pickup: "При получении",
    pay_method_card_sandbox: "Карта (Sandbox)",
    pay_method_kaspi_qr_sandbox: "Kaspi QR (Sandbox)",

    pay_status_unpaid: "Оплата при получении",
    pay_status_paid: "Оплачен",
    pay_status_paid_sandbox: "Оплачено (Sandbox)",
    pay_status_refunded: "Возврат",

    fulfill_pickup: "Самовывоз",
    fulfill_delivery: "Доставка",

    confirm_dialog_title: "Подтвердите действие",
    confirm_dialog_cancel: "Отмена",
    confirm_dialog_ok: "Подтвердить",
    close_aria: "Закрыть",
    footer_text: "ObalAi — умный маркетплейс спасения качественной еды.",

    err_network: "Потеряно соединение. Попробуйте ещё раз.",
    err_invalid_creds: "Неверный email или пароль.",
    err_email_exists: "Этот email уже зарегистрирован. Войдите в аккаунт.",
    err_deactivated: "Этот аккаунт деактивирован.",
    err_forbidden: "У вас нет прав для этого действия.",
    err_validation: "Проверьте корректность введённых данных.",
    err_generic: "Не удалось выполнить запрос. Попробуйте снова.",
    err_session_expired: "Сессия истекла. Войдите снова.",
    err_future_expiry: "Срок годности должен быть в будущем.",
    err_discount_gt_reg: "Цена со скидкой не может превышать обычную цену.",
    err_file_too_big: "Размер изображения не должен превышать 5 МБ.",
  },

  en: {
    page_title: "ObalAi — Surplus Food Rescue Marketplace",
    nav_catalog: "Catalog",
    nav_buyer: "My Account",
    nav_seller: "For Sellers",
    nav_admin: "Admin",
    nav_ai_assistant: "AI Assistant",
    nav_cart: "Cart ({count})",
    nav_sign_in: "Sign in",
    nav_sign_out: "Sign out",
    nav_menu_aria: "Main navigation",
    lang_switcher_aria: "Language selector",

    hero_eyebrow: "Food Rescue Marketplace · Kazakhstan",
    hero_title_1: "Give great food",
    hero_title_em: "a second chance",
    hero_desc:
      "Rescue fresh surplus meals and groceries from local restaurants, cafes, bakeries, and supermarkets up to 70% off.",
    hero_cta_catalog: "Explore catalog",
    hero_cta_ai: "Ask AI Assistant",
    hero_cta_seller: "Partner with us",
    hero_stat_1: "Up to −70% off",
    hero_stat_2: "Live PostgreSQL inventory",
    hero_stat_3: "Multi-store cart",

    catalog_title: "Available offers",
    catalog_count: "{count} offers",
    category_catalog_title: "Browse by category",
    category_catalog_all: "✨ All",
    catalog_search_placeholder: "Search dishes, restaurants, or keywords…",
    catalog_search_btn: "Search",
    catalog_clear_aria: "Clear search",
    catalog_loading: "Loading catalog…",
    catalog_empty: "No active offers available right now.",
    catalog_empty_filtered: "No offers match your search or filters.",
    catalog_more: "Show more",
    filter_all_venues: "All",
    filter_all_categories: "All categories",
    filter_city: "City (all)",
    filter_all_units: "Any unit",
    filter_max_price: "Max price, ₸",
    filter_min_discount: "Discount",
    filter_discount_any: "Any discount",
    filter_discount_20: "20%+ off",
    filter_discount_35: "35%+ off",
    filter_discount_50: "50%+ off",
    sort_expires_asc: "Expiring soonest",
    sort_price_asc: "Lowest price",
    sort_price_desc: "Highest price",
    sort_discount_desc: "Biggest discount",
    filter_apply: "Apply",
    filter_reset: "Reset",

    venue_restaurant: "Restaurant",
    venue_cafe: "Cafe",
    venue_bakery: "Bakery",
    venue_pastry: "Pastry",
    venue_supermarket: "Supermarket",
    venue_grocery: "Grocery",

    unit_piece: "pc",
    unit_kg: "kg",
    unit_portion: "portion",

    role_buyer: "Buyer",
    role_seller: "Seller",
    role_admin: "Admin",

    card_stock: "Left: {qty} {unit}",
    card_expires: "Best before: {date}",
    card_hours_left: "{hours}h left",
    card_mins_left: "{mins}m left",
    card_add_cart: "Add to cart",
    card_details: "Details",
    card_compare: "Compare",
    card_comparing: "Selected",
    card_fav_add: "Save to favorites",
    card_fav_remove: "Remove from favorites",
    card_fav_login_hint: "Sign in as a buyer to save favorite deals.",
    card_seller_hint: "Ordering is available for buyer accounts only.",
    card_switch_buyer: "Sign in as buyer",

    ai_section_title_guest: "AI Smart Highlights",
    ai_section_sub_guest: "Live AI-ranked deals balancing deep discounts and rescue urgency",
    ai_section_title_buyer: "Personalized AI Recommendations",
    ai_section_sub_progress: "Personalization progress: {cur}/{req} actions — showing top live deals below",
    ai_section_sub_ready: "TF-IDF behavioral model ({cur} real interactions)",
    ai_section_refresh: "Refresh",
    ai_section_open_assistant: "Open AI Assistant",
    ai_loading: "Computing AI recommendations…",
    ai_empty: "No AI recommendations available right now.",
    ai_score_badge: "AI · {score}",
    ai_lift_badge: "AI +{lift}",

    ai_modal_title: "ObalAi AI Assistant",
    ai_modal_subtitle: "Tell me your budget, craving, or venue type — I pick live offers directly from PostgreSQL.",
    ai_modal_query_placeholder: "e.g., Build a restaurant dinner under 2500 ₸…",
    ai_modal_budget_placeholder: "Budget, ₸",
    ai_modal_venue_any: "Any venue",
    ai_modal_send: "Ask AI",
    ai_modal_thinking: "Analyzing live PostgreSQL inventory…",
    ai_modal_bundle_total: "Bundle total",
    ai_modal_bundle_savings: "Total savings",
    ai_modal_food_saved: "Food rescued",
    ai_modal_add_bundle: "Add bundle to cart ({count})",
    ai_modal_add_bundle_go: "Add bundle & checkout →",
    ai_modal_bundle_added: "Added {count} items to your cart!",
    ai_modal_match: "{pct}% match",

    wsm_bar_selected: "Selected to compare: {count}",
    wsm_bar_compare: "Compare (WSM)",
    wsm_bar_clear: "Clear",
    wsm_bar_min_hint: "Select at least 2 items",
    wsm_modal_title: "WSM Smart Comparison",
    wsm_modal_subtitle: "Tune criteria weights to rank your shortlisted deals objectively.",
    wsm_weight_discount: "Discount (%)",
    wsm_weight_freshness: "Freshness (%)",
    wsm_weight_price: "Low Price (%)",
    wsm_recalc: "Recalculate",
    wsm_excluded_note: "Note: excluded criteria ({excluded}); weights are normalized automatically.",
    wsm_best_badge: "#1 Best Pick",
    wsm_rank_badge: "Rank #{rank}",
    wsm_score_label: "WSM Score: {score}",
    wsm_loading: "Calculating WSM ranking…",

    detail_back: "Back to catalog",
    detail_info_title: "Key details",
    detail_no_desc: "No description provided.",
    detail_expiry: "Best before: {date}",
    detail_stock: "Available stock: {qty} {unit}",
    detail_policy: "Free pickup. Delivery 500 ₸ per store (FREE from 3,000 ₸ per store). Pay on pickup or via Sandbox.",
    detail_savings: "Savings per unit: {amount} ₸",
    detail_pickup_title: "Venue & location",
    detail_working_hours: "Hours: {hours}",
    detail_phone: "Phone: {phone}",
    detail_qty_label: "Quantity",
    detail_add_cart: "Add to cart",
    detail_buy_now: "Checkout now →",

    checkout_title: "Cart & Multi-Store Checkout",
    step_1: "1. Cart",
    step_2: "2. Checkout",
    step_3: "3. Confirmation",
    checkout_empty_title: "Your cart is empty",
    checkout_empty_desc: "Add surplus meals from the catalog or let our AI Assistant build a bundle for you.",
    checkout_go_catalog: "Browse catalog",
    checkout_step_items: "01 / Cart items (multi-store supported)",
    checkout_items_title: "Items grouped by venue",
    checkout_clear: "Clear cart",
    checkout_store_subtotal: "Venue subtotal:",
    checkout_store_delivery: "Delivery fee:",
    checkout_delivery_free: "Free",
    checkout_free_delivery_hint: "Add {amount} ₸ more from this venue for free delivery",
    checkout_remove: "Remove",
    checkout_step_fulfill: "02 / Fulfillment & contact",
    checkout_pickup_title: "Pickup · Free",
    checkout_pickup_desc: "Pick up directly at each venue",
    checkout_delivery_title: "Delivery · 500 ₸ / store",
    checkout_delivery_desc: "Free when store subtotal is 3,000 ₸ or more",
    checkout_pickup_locations: "Pickup locations",
    checkout_delivery_address: "Delivery address",
    checkout_delivery_address_ph: "e.g., Almaty, Abay Ave 15, Apt 24",
    checkout_delivery_phone: "Contact phone",
    checkout_delivery_phone_ph: "+7 777 123 45 67",
    checkout_step_payment: "03 / Payment method",
    checkout_pay_pickup_title: "Pay on pickup / delivery",
    checkout_pay_pickup_desc: "Cash or card terminal on handoff",
    checkout_pay_card_title: "Bank card",
    checkout_pay_card_desc: "Simulated card checkout (no real charge)",
    checkout_pay_kaspi_title: "Kaspi QR",
    checkout_pay_kaspi_desc: "Simulated QR checkout (no real transfer)",
    sandbox_badge: "Test / Sandbox",
    sandbox_card_fill: "Fill test card",
    sandbox_card_number: "Card number",
    sandbox_card_expiry: "Expiry (MM/YY)",
    sandbox_card_cvc: "CVC",
    sandbox_card_notice: "Test Sandbox mode: validated with Luhn check, no real charge is made.",
    sandbox_kaspi_notice: "Test Kaspi QR (Sandbox): confirming marks your order as paid_sandbox immediately.",
    checkout_summary_title: "Order summary",
    checkout_sum_stores: "Venues:",
    checkout_sum_original: "Original value:",
    checkout_sum_savings: "Total savings:",
    checkout_sum_delivery: "Delivery fees:",
    checkout_sum_total: "Grand total:",
    checkout_confirm_btn: "Confirm order →",
    checkout_submitting: "Placing orders…",
    checkout_auth_guest: "Sign in or register as a buyer to complete checkout. Your cart is preserved.",
    checkout_auth_seller: "You are signed in as a seller or admin. Switch to a buyer account to place orders — your cart stays saved.",
    checkout_login_btn: "Sign in (cart saved)",
    checkout_register_btn: "Register as buyer",
    checkout_need_address: "Please enter a delivery address.",
    checkout_invalid_card: "Please check your card details (or click 'Fill test card').",
    checkout_added_msg: "Added “{name}” to cart.",

    confirm_title: "Order confirmed!",
    confirm_subtitle: "Created {count} order(s). Show your pickup code at each venue.",
    confirm_partial_errors: "Some store items could not be reserved:",
    confirm_grand_total: "Grand total: {amount} ₸",
    confirm_delivery_fee: "Delivery: {amount} ₸",
    confirm_savings: "Saved: {amount} ₸",
    confirm_payment_ref: "Payment ref: {ref}",
    confirm_to_orders: "View my orders",
    confirm_to_catalog: "Back to catalog",

    buyer_title: "Buyer Portal",
    buyer_subtitle: "Track orders, manage saved deals, and update your profile.",
    buyer_tab_orders: "My Orders",
    buyer_tab_favorites: "Favorites",
    buyer_tab_profile: "Profile",
    buyer_orders_empty: "You have no orders yet.",
    buyer_orders_loading: "Loading orders…",
    buyer_order_qr_show: "Show QR",
    buyer_order_qr_hide: "Hide QR",
    buyer_order_cancel: "Cancel order",
    buyer_order_cancel_confirm: "Cancel order #{code}? Reserved stock will be returned to the catalog.",
    buyer_order_cancelled: "Order cancelled successfully.",
    buyer_favs_empty: "No favorites yet. Click ♡ on any catalog card to save it.",
    buyer_favs_unavailable: "Currently unavailable",
    buyer_profile_heading: "Personal details",
    buyer_profile_name: "Full name",
    buyer_profile_phone: "Phone number",
    buyer_profile_address: "Default delivery address",
    buyer_profile_save: "Save profile",
    buyer_profile_saved: "Profile updated successfully.",
    buyer_pw_heading: "Change password",
    buyer_pw_current: "Current password",
    buyer_pw_new: "New password (min 8 chars)",
    buyer_pw_confirm: "Confirm new password",
    buyer_pw_save: "Update password",
    buyer_pw_mismatch: "New passwords do not match.",
    buyer_pw_saved: "Password updated successfully.",

    seller_title: "Seller Portal",
    seller_subtitle: "Manage your venue, publish surplus batches with photos, apply Seller AI pricing, and fulfill orders.",
    seller_gate_title: "Seller account required",
    seller_gate_guest: "Sign in or register as a seller to set up your venue and publish surplus food batches.",
    seller_gate_wrong_role: "This workspace is available for seller accounts only.",
    seller_register_btn: "Register as seller",
    seller_store_step: "01 / Venue profile",
    seller_store_heading: "Your venue",
    seller_store_edit: "Edit",
    seller_store_cancel_edit: "Cancel",
    seller_store_name: "Venue name",
    seller_store_type: "Venue type",
    seller_store_city: "City",
    seller_store_address: "Address",
    seller_store_phone: "Phone",
    seller_store_hours: "Working hours",
    seller_store_desc: "Description",
    seller_store_active: "Venue active (visible in catalog)",
    seller_store_save: "Save venue",
    seller_store_saved: "Venue saved successfully.",
    seller_ai_step: "AI / Pricing advisor",
    seller_ai_heading: "Seller AI Pricing & Demand Insights",
    seller_ai_apply: "Apply AI price ({price} ₸)",
    seller_ai_applied: "Updated “{name}” price to {price} ₸!",
    seller_ai_optimal: "Price optimal",
    seller_ai_risk_high: "High risk",
    seller_ai_risk_medium: "Medium risk",
    seller_ai_risk_low: "Low risk",
    seller_batch_step: "02 / New batch",
    seller_batch_heading: "Publish surplus batch",
    seller_batch_need_store: "Create your venue profile first to publish batches.",
    seller_batch_inactive_store: "Activate your venue to publish new batches.",
    seller_batch_name: "Product / dish name",
    seller_batch_category: "Category",
    seller_batch_unit: "Unit",
    seller_batch_desc: "Description",
    seller_batch_qty: "Quantity",
    seller_batch_reg_price: "Regular price, ₸",
    seller_batch_disc_price: "Discount price, ₸",
    seller_batch_expires: "Expires at",
    seller_batch_photo: "Product photo (JPEG/PNG/WebP ≤ 5MB)",
    seller_batch_photo_url: "Or photo URL (/static/... or https://...)",
    seller_batch_uploading: "Uploading photo…",
    seller_batch_uploaded: "Photo uploaded!",
    seller_batch_publish: "Publish batch",
    seller_batch_published: "“{name}” published to the catalog.",
    seller_batch_view_catalog: "View in catalog →",
    seller_batches_step: "03 / My batches",
    seller_batches_heading: "Published batches",
    seller_batches_empty: "No batches published yet.",
    seller_batch_expiring_soon: "Expiring soon (< 8h)",
    seller_batch_edit: "Edit",
    seller_batch_pause: "Pause",
    seller_batch_resume: "Resume",
    seller_batch_delete: "Delete",
    seller_batch_delete_confirm: "Delete batch “{name}”? Batches with existing orders will be archived.",
    seller_batch_edit_title: "Edit batch",
    seller_batch_save_changes: "Save changes",
    seller_orders_step: "04 / Incoming orders",
    seller_orders_heading: "Venue orders",
    seller_orders_empty: "No orders in this status.",
    seller_order_accept: "Accept",
    seller_order_reject: "Reject",
    seller_order_ready: "Mark ready",
    seller_order_complete: "Complete",
    seller_order_buyer: "Buyer: {buyer}",
    seller_order_updated: "Order #{code} updated: {status}.",

    admin_title: "Admin Panel",
    admin_subtitle: "Live PostgreSQL KPIs and platform moderation.",
    admin_kpi_users: "Users",
    admin_kpi_stores: "Venues",
    admin_kpi_batches: "Active batches",
    admin_kpi_orders: "Total orders",
    admin_kpi_gmv: "Total GMV",
    admin_kpi_savings: "Buyer savings",
    admin_tab_users: "Users",
    admin_tab_stores: "Stores",
    admin_tab_batches: "Batches",
    admin_tab_orders: "Orders",
    admin_ban: "Ban",
    admin_unban: "Unban",
    admin_deactivate: "Deactivate",
    admin_activate: "Activate",
    admin_remove: "Remove",
    admin_active: "Active",
    admin_inactive: "Inactive",
    admin_confirm_ban: "Deactivate user account “{email}”?",
    admin_confirm_unban: "Reactivate user account “{email}”?",
    admin_confirm_store_off: "Deactivate store “{name}”?",
    admin_confirm_store_on: "Activate store “{name}”?",
    admin_confirm_batch_del: "Remove batch “{name}” from the platform?",
    admin_col_user: "User",
    admin_col_role: "Role",
    admin_col_phone: "Phone",
    admin_col_status: "Status",
    admin_col_created: "Joined",
    admin_col_actions: "Actions",
    admin_col_store: "Store",
    admin_col_type: "Type",
    admin_col_city: "City",
    admin_col_owner: "Owner",
    admin_col_batches: "Batches",
    admin_col_product: "Product",
    admin_col_price: "Price",
    admin_col_stock: "Stock",
    admin_col_order: "Order",
    admin_col_buyer: "Buyer",
    admin_col_fulfillment: "Fulfillment / Payment",
    admin_col_total: "Total",

    auth_login_title: "Sign in to ObalAi",
    auth_register_title: "Create account",
    auth_email: "Email address",
    auth_password: "Password",
    auth_confirm_password: "Confirm password",
    auth_full_name: "Full name",
    auth_phone: "Phone number",
    auth_role_legend: "Account role",
    auth_seller_store_legend: "Venue info (optional — open your store immediately)",
    auth_login_btn: "Sign in",
    auth_register_btn: "Create account",
    auth_switch_to_register: "New here? Create an account",
    auth_switch_to_login: "Already have an account? Sign in",
    auth_pw_mismatch: "Passwords do not match.",

    status_reserved: "Reserved",
    status_accepted: "Accepted",
    status_rejected: "Rejected",
    status_ready: "Ready",
    status_completed: "Completed",
    status_cancelled: "Cancelled",
    status_expired: "Expired",

    batch_status_active: "Active",
    batch_status_paused: "Paused",
    batch_status_sold_out: "Sold out",
    batch_status_expired: "Expired",

    pay_method_pay_on_pickup: "Pay on pickup",
    pay_method_pay_at_pickup: "Pay on pickup",
    pay_method_card_sandbox: "Card (Sandbox)",
    pay_method_kaspi_qr_sandbox: "Kaspi QR (Sandbox)",

    pay_status_unpaid: "Pay on handoff",
    pay_status_paid: "Paid",
    pay_status_paid_sandbox: "Paid (Sandbox)",
    pay_status_refunded: "Refunded",

    fulfill_pickup: "Pickup",
    fulfill_delivery: "Delivery",

    confirm_dialog_title: "Confirm action",
    confirm_dialog_cancel: "Cancel",
    confirm_dialog_ok: "Confirm",
    close_aria: "Close",
    footer_text: "ObalAi — smart surplus food rescue marketplace.",

    err_network: "Connection lost. Please try again.",
    err_invalid_creds: "Invalid email or password.",
    err_email_exists: "This email is already registered. Please sign in.",
    err_deactivated: "This user account is deactivated.",
    err_forbidden: "You do not have permission for this action.",
    err_validation: "Please check your input fields.",
    err_generic: "Request failed. Please try again.",
    err_session_expired: "Session expired. Please sign in again.",
    err_future_expiry: "Expiry time must be in the future.",
    err_discount_gt_reg: "Discount price cannot exceed regular price.",
    err_file_too_big: "Image file must be 5 MB or smaller.",
  },
};

let currentLang = readSavedLang();
const listeners = new Set();

function readSavedLang() {
  try {
    const saved = localStorage.getItem(LANG_STORAGE_KEY);
    if (saved && SUPPORTED_LANGS.has(saved)) return saved;
  } catch {
    // ignore storage errors
  }
  return "kk";
}

export function getLang() {
  return currentLang;
}

export function setLang(lang) {
  if (!SUPPORTED_LANGS.has(lang) || lang === currentLang) return;
  currentLang = lang;
  try {
    localStorage.setItem(LANG_STORAGE_KEY, lang);
  } catch {
    // ignore storage errors
  }
  document.documentElement.lang = lang;
  document.title = t("page_title");
  applyStaticTranslations();
  for (const fn of listeners) {
    try {
      fn(lang);
    } catch {
      // isolate listener errors
    }
  }
}

export function onLangChange(fn) {
  listeners.add(fn);
  return () => listeners.delete(fn);
}

export function t(key, vars = null) {
  const dict = TRANSLATIONS[currentLang] || TRANSLATIONS.kk;
  let str = dict[key] ?? TRANSLATIONS.en[key] ?? key;
  if (vars) {
    for (const [k, v] of Object.entries(vars)) {
      str = str.replaceAll(`{${k}}`, String(v));
    }
  }
  return str;
}

export function localeForLang() {
  if (currentLang === "ru") return "ru-KZ";
  if (currentLang === "en") return "en-GB";
  return "kk-KZ";
}

export function formatMoney(value) {
  return new Intl.NumberFormat(localeForLang(), {
    minimumFractionDigits: 0,
    maximumFractionDigits: 2,
  }).format(Number(value || 0));
}

export function formatQty(value) {
  return new Intl.NumberFormat(localeForLang(), {
    maximumFractionDigits: 3,
  }).format(Number(value || 0));
}

export function formatDate(value) {
  if (!value) return "";
  const d = value instanceof Date ? value : new Date(value);
  if (Number.isNaN(d.getTime())) return "";
  return new Intl.DateTimeFormat(localeForLang(), {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
  }).format(d);
}

export function hoursUntil(isoDate) {
  const ms = new Date(isoDate).getTime() - Date.now();
  return Math.max(0, ms / 3600000);
}

export function formatExpiryPill(isoDate) {
  const hrs = hoursUntil(isoDate);
  if (hrs < 1) {
    return {
      text: t("card_mins_left", { mins: Math.max(1, Math.round(hrs * 60)) }),
      urgent: true,
    };
  }
  return {
    text: t("card_hours_left", { hours: hrs < 10 ? hrs.toFixed(1) : Math.round(hrs) }),
    urgent: hrs <= 8,
  };
}

export function venueTypeLabel(type) {
  return t(`venue_${type || "grocery"}`);
}

export function unitLabel(unit) {
  return t(`unit_${unit || "piece"}`);
}

export function roleLabel(role) {
  return t(`role_${role || "buyer"}`);
}

export function orderStatusLabel(status) {
  return t(`status_${status}`) || status;
}

export function batchStatusLabel(status) {
  return t(`batch_status_${status}`) || status;
}

export function paymentMethodLabel(method) {
  return t(`pay_method_${method || "pay_on_pickup"}`);
}

export function paymentStatusLabel(status) {
  return t(`pay_status_${status || "unpaid"}`);
}

export function fulfillmentLabel(method) {
  return t(`fulfill_${method || "pickup"}`);
}

export function riskLabel(risk) {
  return t(`seller_ai_risk_${risk || "low"}`);
}

export function escapeHtml(str) {
  return String(str ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

export function safeImageUrl(url) {
  if (!url || typeof url !== "string") return FALLBACK_SVG;
  const trimmed = url.trim();
  if (
    trimmed.startsWith("/static/") ||
    trimmed.startsWith("https://") ||
    trimmed.startsWith("http://")
  ) {
    return trimmed;
  }
  return FALLBACK_SVG;
}

export function getFallbackImage() {
  return FALLBACK_SVG;
}

export function createProductImage(url, alt = "", { eager = false, className = "media-img" } = {}) {
  const img = document.createElement("img");
  img.className = className;
  img.alt = alt;
  img.loading = eager ? "eager" : "lazy";
  img.decoding = "async";
  img.src = safeImageUrl(url);
  img.addEventListener("error", () => {
    if (img.src !== FALLBACK_SVG) img.src = FALLBACK_SVG;
  });
  return img;
}

export function renderQrSvg(code, { size = 148, fg = "#244a31" } = {}) {
  const grid = 15;
  const margin = 12;
  const cell = Math.floor((size - margin * 2) / grid);
  let hash = 2166136261;
  const text = String(code || "OB-00000000");
  for (let i = 0; i < text.length; i += 1) {
    hash ^= text.charCodeAt(i);
    hash = Math.imul(hash, 16777619);
  }
  let rects = "";
  const isFinder = (r, c) =>
    (r < 5 && c < 5) || (r < 5 && c >= grid - 5) || (r >= grid - 5 && c < 5);

  for (let r = 0; r < grid; r += 1) {
    for (let c = 0; c < grid; c += 1) {
      let on = false;
      if (isFinder(r, c)) {
        const lr = r < 5 ? r : r - (grid - 5);
        const lc = c < 5 ? c : c - (grid - 5);
        on =
          lr === 0 ||
          lr === 4 ||
          lc === 0 ||
          lc === 4 ||
          (lr >= 1 && lr <= 3 && lc >= 1 && lc <= 3 && !(lr === 2 && lc === 2));
      } else {
        hash = Math.imul(hash ^ (r * 31 + c * 17 + 7), 16777619);
        on = (hash >>> 0) % 2 === 1;
      }
      if (on) {
        const x = margin + c * cell;
        const y = margin + r * cell;
        rects += `<rect x="${x}" y="${y}" width="${cell}" height="${cell}" fill="${fg}"/>`;
      }
    }
  }
  return `<svg viewBox="0 0 ${size} ${size}" width="${size}" height="${size}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="${escapeHtml(text)}"><rect width="${size}" height="${size}" rx="12" fill="#ffffff" stroke="#d9dacb"/>${rects}</svg>`;
}

export function translateError(error) {
  if (!error || typeof error.status !== "number") return t("err_network");
  const detail = typeof error.detail === "string" ? error.detail : "";
  switch (detail) {
    case "Invalid email or password":
      return t("err_invalid_creds");
    case "Email is already registered":
      return t("err_email_exists");
    case "User account is deactivated":
      return t("err_deactivated");
    case "Invalid or expired token":
    case "Bearer token required":
      return t("err_session_expired");
    default:
      if (detail) return detail;
      if (error.status === 403) return t("err_forbidden");
      if (error.status === 422) return t("err_validation");
      return t("err_generic");
  }
}

/**
 * Progressive-enhancement light-dismiss fallback for <dialog closedby="any">
 * per Modern Web Guidance (for Safari / browsers without closedBy).
 */
export function setupDialogLightDismiss(dialog, onBeforeClose = null) {
  if (!dialog) return;
  if (!("closedBy" in HTMLDialogElement.prototype)) {
    dialog.addEventListener("click", (event) => {
      if (event.target !== dialog) return;
      const rect = dialog.getBoundingClientRect();
      const inside =
        rect.top <= event.clientY &&
        event.clientY <= rect.top + rect.height &&
        rect.left <= event.clientX &&
        event.clientX <= rect.left + rect.width;
      if (inside) return;
      if (onBeforeClose && onBeforeClose() === false) return;
      dialog.close("dismiss");
    });
  }
}

let confirmResolver = null;

export function initConfirmDialog() {
  const dialog = document.getElementById("confirm-action-dialog");
  const okBtn = document.getElementById("confirm-action-ok");
  const cancelBtn = document.getElementById("confirm-action-cancel");
  const closeBtn = document.getElementById("confirm-action-close");
  if (!dialog) return;
  setupDialogLightDismiss(dialog);

  const settle = (value) => {
    const resolve = confirmResolver;
    confirmResolver = null;
    if (dialog.open) dialog.close();
    if (resolve) resolve(value);
  };
  okBtn?.addEventListener("click", () => settle(true));
  cancelBtn?.addEventListener("click", () => settle(false));
  closeBtn?.addEventListener("click", () => settle(false));
  dialog.addEventListener("close", () => {
    if (confirmResolver) {
      const resolve = confirmResolver;
      confirmResolver = null;
      resolve(false);
    }
  });
}

export function askConfirm(message, { title = null, okLabel = null, danger = true } = {}) {
  const dialog = document.getElementById("confirm-action-dialog");
  if (!dialog) return Promise.resolve(false);
  const titleEl = document.getElementById("confirm-action-title");
  const msgEl = document.getElementById("confirm-action-message");
  const okBtn = document.getElementById("confirm-action-ok");
  const cancelBtn = document.getElementById("confirm-action-cancel");

  titleEl.textContent = title || t("confirm_dialog_title");
  msgEl.textContent = message;
  okBtn.textContent = okLabel || t("confirm_dialog_ok");
  okBtn.className = danger ? "button button-danger" : "button button-primary";
  cancelBtn.textContent = t("confirm_dialog_cancel");

  return new Promise((resolve) => {
    confirmResolver = resolve;
    if (!dialog.open) dialog.showModal();
    okBtn.focus();
  });
}

export function applyStaticTranslations() {
  document.querySelectorAll("[data-i18n]").forEach((el) => {
    const key = el.getAttribute("data-i18n");
    if (key) el.textContent = t(key);
  });
  document.querySelectorAll("[data-i18n-placeholder]").forEach((el) => {
    const key = el.getAttribute("data-i18n-placeholder");
    if (key) el.setAttribute("placeholder", t(key));
  });
  document.querySelectorAll("[data-i18n-aria]").forEach((el) => {
    const key = el.getAttribute("data-i18n-aria");
    if (key) el.setAttribute("aria-label", t(key));
  });
  document.querySelectorAll("[data-lang-btn]").forEach((btn) => {
    const active = btn.getAttribute("data-lang-btn") === currentLang;
    btn.setAttribute("aria-pressed", String(active));
    btn.classList.toggle("active", active);
  });
}

export const VENUE_TYPES = [
  "restaurant",
  "cafe",
  "bakery",
  "pastry",
  "supermarket",
  "grocery",
];

// ==================== UNIVERSAL MULTILINGUAL CATALOG LOCALIZATION (KK / RU / EN) ====================

const CATEGORY_CATALOG_I18N = {
  drinks: { icon: "🥤", kk: "Сусындар", ru: "Напитки", en: "Drinks" },
  bakery: { icon: "🥐", kk: "Нан және тоқаштар", ru: "Хлеб и выпечка", en: "Bread & Bakery" },
  dairy: { icon: "🥛", kk: "Сүт өнімдері", ru: "Молочные продукты", en: "Dairy" },
  "restaurant-meals": { icon: "🍽️", kk: "Мейрамхана тағамдары", ru: "Ресторанные блюда", en: "Restaurant Meals" },
  "ready-meals": { icon: "🥗", kk: "Дайын тағамдар", ru: "Готовая еда и салаты", en: "Ready Meals" },
  "desserts-coffee": { icon: "🍰", kk: "Тәттілер мен кофе", ru: "Десерты и кофе", en: "Desserts & Coffee" },
  produce: { icon: "🍅", kk: "Көкөністер мен жемістер", ru: "Овощи и фрукты", en: "Fruits & Veggies" },
  groceries: { icon: "🛒", kk: "Азық-түлік", ru: "Бакалея", en: "Groceries" },
  "surprise-boxes": { icon: "🎁", kk: "Сюрприз-бокстар", ru: "Сюрприз-боксы", en: "Surprise Boxes" },
};

const PRODUCT_CATALOG_I18N = [
  {
    kk: { name: "Ташкент палауы (сиыр етімен)", desc: "Балғын сиыр еті, сары сәбіз, ноқат және дәмдеуіштермен қазанда пісірілген палау + тандыр нан." },
    ru: { name: "Ташкентский плов (с говядиной)", desc: "Плов из казана со свежей говядиной, жёлтой морковью, нутом и специями + тандырная лепёшка." },
    en: { name: "Tashkent Beef Pilaf (Plov)", desc: "Slow-cooked cauldron pilaf with tender beef, yellow carrots, chickpeas, spices, and tandoor bread." },
  },
  {
    kk: { name: "Қолдан жасалған етті манты (5 дана) + қаймақ", desc: "Буға пісірілген ірі манты, сиыр еті мен пияз салмасы, фермерлік қаймақпен." },
    ru: { name: "Домашние мясные манты (5 шт) + сметана", desc: "Крупные манты на пару с рубленой говядиной и луком, подаются с фермерской сметаной." },
    en: { name: "Handmade Beef Manty Dumplings (5 pcs) + Sour Cream", desc: "Steamed Central Asian dumplings filled with chopped beef and onion, served with farm sour cream." },
  },
  {
    kk: { name: "Мейрамхана кешкі Сюрприз-боксы (2 порция)", desc: "Бас аспаздың бүгінгі 2 ыстық тағамы мен салаты — тағам ысырабын азайтатын тиімді сет." },
    ru: { name: "Вечерний Сюрприз-бокс от ресторана (2 порции)", desc: "2 горячих блюда и салат дня от шеф-повара — выгодный набор для спасения еды." },
    en: { name: "Chef's Evening Surprise Box (2 Portions)", desc: "Two hot main dishes and a fresh salad of the day curated by the chef to prevent food waste." },
  },
  {
    kk: { name: "Неаполитан Маргарита пиццасы (32 см)", desc: "Отын пешінде піскен жұқа қамыр, моцарелла ірімшігі, жаңа базилик және томат соусы." },
    ru: { name: "Неаполитанская пицца Маргарита (32 см)", desc: "Тонкое тесто из дровяной печи, сыр моцарелла, свежий базилик и томатный соус." },
    en: { name: "Neapolitan Margherita Pizza (32 cm)", desc: "Wood-fired thin crust pizza with fresh mozzarella, basil leaves, and rich tomato sauce." },
  },
  {
    kk: { name: "Гриль лосось және Цезарь салаты", desc: "Грильде қуырылған лосось филесі, қытырлақ ромэн салаты және пармезан." },
    ru: { name: "Лосось на гриле и салат Цезарь", desc: "Филе лосося на гриле с хрустящим салатом ромэн и сыром пармезан." },
    en: { name: "Grilled Salmon & Caesar Salad", desc: "Char-grilled salmon fillet served with crisp romaine lettuce, parmesan, and Caesar dressing." },
  },
  {
    kk: { name: "Блэк Ангус бургер + картоп фри", desc: "Шырынды мрамор сиыр етінен котлет, чеддер, бриошь наны және үй соусы." },
    ru: { name: "Бургер Блэк Ангус + картофель фри", desc: "Сочная котлета из мраморной говядины, сыр чеддер, булочка бриошь и фирменный соус." },
    en: { name: "Black Angus Burger + Crispy Fries", desc: "Juicy marbled beef patty, melted cheddar, toasted brioche bun, house sauce, and golden fries." },
  },
  {
    kk: { name: "Филадельфия ролл сеті (16 дана)", desc: "Норвегиялық лосось, крем-чиз және балғын қиярмен 2 толық ролл." },
    ru: { name: "Сет роллов Филадельфия (16 шт)", desc: "2 полноценных ролла с норвежским лососем, крем-чизом и свежим огурцом." },
    en: { name: "Philadelphia Sushi Roll Set (16 pcs)", desc: "Two full sushi rolls made with Norwegian salmon, creamy cheese, and crisp cucumber." },
  },
  {
    kk: { name: "Поке-боул лосось және авокадомен", desc: "Жапон күріші, балғын лосось, піскен авокадо, эдамаме және кунжут соусы." },
    ru: { name: "Поке-боул с лососем и авокадо", desc: "Японский рис, свежий лосось, спелый авокадо, эдамаме и кунжутный соус." },
    en: { name: "Salmon & Avocado Poke Bowl", desc: "Japanese rice bowl topped with fresh salmon, ripe avocado, edamame, and sesame dressing." },
  },
  {
    kk: { name: "Сан-Себастьян чизкейкі + капучино", desc: "Кілегейлі испан чизкейкі бельгиялық шоколад соусымен және балғын кофе." },
    ru: { name: "Чизкейк Сан-Себастьян + капучино", desc: "Нежный сливочный испанский чизкейк с бельгийским шоколадом и свежим капучино." },
    en: { name: "San Sebastian Cheesecake + Cappuccino", desc: "Creamy Basque burnt cheesecake drizzled with Belgian chocolate paired with fresh cappuccino." },
  },
  {
    kk: { name: "Десерт Сюрприз-боксы (3 тәтті)", desc: "Күннің үздік 3 авторлық пирожныйы мен жидек тарты — 48% жеңілдік." },
    ru: { name: "Десертный Сюрприз-бокс (3 сладости)", desc: "3 лучших авторских пирожных дня и ягодный тарт со скидкой 48%." },
    en: { name: "Pastry Chef's Dessert Surprise Box (3 Treats)", desc: "Three artisan pastries and a fresh berry tart selected daily at 48% off." },
  },
  {
    kk: { name: "Жасыл боул авокадо және киноамен", desc: "Киноа, авокадо, черри қызанағы, микрокөк және лимон-зәйтүн тұздығы." },
    ru: { name: "Зелёный боул с авокадо и киноа", desc: "Киноа, авокадо, томаты черри, микрозелень и лимонно-оливковая заправка." },
    en: { name: "Green Quinoa & Avocado Bowl", desc: "Wholesome quinoa, ripe avocado, cherry tomatoes, microgreens, and lemon-olive oil dressing." },
  },
  {
    kk: { name: "Француз круассан жиынтығы (3 дана)", desc: "Таза сары маймен пісірілген қытырлақ круассандар — кешкі партия." },
    ru: { name: "Набор французских круассанов (3 шт)", desc: "Хрустящие круассаны на натуральном сливочном масле — свежая вечерняя партия." },
    en: { name: "French Butter Croissant Box (3 pcs)", desc: "Flaky golden croissants baked with pure butter — evening bakery batch." },
  },
  {
    kk: { name: "Ашытқылы қол наны (Sourdough)", desc: "Бүгін таңертең тас пеште піскен табиғи ашытқылы нан." },
    ru: { name: "Ремесленный хлеб на закваске (Sourdough)", desc: "Натуральный хлеб на закваске, испечённый сегодня утром в каменной печи." },
    en: { name: "Artisan Sourdough Loaf", desc: "Naturally leavened sourdough bread baked fresh this morning in a stone deck oven." },
  },
  {
    kk: { name: "Фермерлік сүт + сүзбе 5% жиынтығы", desc: "Табиғи фермерлік сүт 1 л және 5% сүзбе 250 г, салқын сөреде сақталған." },
    ru: { name: "Фермерское молоко + творог 5% (набор)", desc: "Натуральное фермерское молоко 1 л и творог 5% (250 г) с охлаждаемой витрины." },
    en: { name: "Farm Milk (1 L) + 5% Cottage Cheese Set", desc: "Fresh farm whole milk (1 L) paired with 5% cottage cheese (250 g), kept chilled." },
  },
  {
    kk: { name: "Жаңа көкөніс пен көк себеті (2 кг)", desc: "Піскен қызанақ, қияр, сәбіз және жаңа көкшөп жиынтығы." },
    ru: { name: "Корзина свежих овощей и зелени (2 кг)", desc: "Спелые томаты, огурцы, морковь и пучок ароматной свежей зелени." },
    en: { name: "Fresh Vegetables & Herbs Basket (2 kg)", desc: "Seasonal selection of ripe tomatoes, cucumbers, carrots, and fresh garden herbs." },
  },
  {
    kk: { name: "Жаңа сығылған апельсин шырыны (0.5 л)", desc: "Қантсыз 100% табиғи апельсин фреші, бүгін таңертең құйылған." },
    ru: { name: "Свежевыжатый апельсиновый сок (0.5 л)", desc: "100% натуральный апельсиновый фреш без сахара, отжатый сегодня утром." },
    en: { name: "Freshly Squeezed Orange Juice (0.5 L)", desc: "100% pure cold-pressed orange juice with no added sugar, bottled this morning." },
  },
  {
    kk: { name: "Мұзды латте + матча жиынтығы (2 стақан)", desc: "Specialty арабикадан мұзды латте және жапон матча-латтесі — қос сусын сеті." },
    ru: { name: "Айс-латте + матча-латте сет (2 стакана)", desc: "Освежающий айс-латте из спешелти-арабики и нежный японский матча-латте." },
    en: { name: "Iced Latte & Matcha Latte Duo (2 Cups)", desc: "Specialty arabica iced latte paired with creamy ceremonial-grade Japanese matcha latte." },
  },
  {
    kk: { name: "Үй лимонады: манго-маракуйя (1 л)", desc: "Жаңа манго пюресі, маракуйя, жалбыз және газдалған судан жасалған салқын сусын." },
    ru: { name: "Домашний лимонад: манго-маракуйя (1 л)", desc: "Освежающий авторский лимонад с пюре манго, маракуйей и свежей мятой." },
    en: { name: "Homemade Mango-Passionfruit Lemonade (1 L)", desc: "Sparkling house-made lemonade crafted with mango puree, passionfruit, and fresh mint." },
  },
  {
    kk: { name: "Табиғи алма-жидек морсы (1 л)", desc: "Алматы апорты мен орман жидектерінен қайнатылған дәруменді салқын морс." },
    ru: { name: "Натуральный яблочно-ягодный морс (1 л)", desc: "Витаминный домашний морс из алматинских яблок и лесных ягод без консервантов." },
    en: { name: "Natural Apple & Forest Berry Fruit Drink (1 L)", desc: "Refreshing homemade fruit drink brewed from Almaty apples and wild berries." },
  },
  {
    kk: { name: "Мерекелік макаронс жиынтығы (6 дана)", desc: "Пісте, таңқурай, ваниль және шоколад дәмді француз макаронстары." },
    ru: { name: "Набор французских макаронс (6 шт)", desc: "Ассорти нежных макаронс: фисташка, малина, мадагаскарская ваниль и шоколад." },
    en: { name: "Artisan French Macarons Box (6 pcs)", desc: "Assorted pistachio, raspberry, Madagascar vanilla, and dark chocolate macarons." },
  },
  {
    kk: { name: "Құлпынайлы мильфей + шәй сеті", desc: "Қытырлақ қабатты қамыр, ваниль кремі, балғын құлпынай және хош иісті шәй." },
    ru: { name: "Клубничный мильфей + чайный сет", desc: "Хрустящее слоёное тесто с ванильным кремом, свежей клубникой и ароматным чаем." },
    en: { name: "Strawberry Mille-Feuille + Tea Set", desc: "Crisp caramelized puff pastry layered with vanilla custard, fresh strawberries, and tea." },
  },
  {
    kk: { name: "Органикалық зәйтүн майы мен паста жиынтығы", desc: "Extra Virgin зәйтүн майы (250 мл), итальян пастасы (500 г) және песто соусы." },
    ru: { name: "Набор: оливковое масло и паста", desc: "Оливковое масло Extra Virgin (250 мл), итальянская паста (500 г) и соус песто." },
    en: { name: "Organic Olive Oil & Italian Pasta Pack", desc: "Extra Virgin olive oil (250 ml), artisanal durum wheat pasta (500 g), and basil pesto." },
  },
  {
    kk: { name: "Балғын багет және фермерлік ірімшік жиынтығы", desc: "Қытырлақ француз багеті мен гауда ірімшігі (200 г) — таңғы асқа дайын сет." },
    ru: { name: "Свежий багет и фермерский сыр (набор)", desc: "Хрустящий французский багет и выдержанный сыр гауда (200 г) — идеально к завтраку." },
    en: { name: "Fresh French Baguette & Farm Cheese Set", desc: "Crusty freshly baked baguette paired with aged farm Gouda cheese (200 g)." },
  },
  {
    aliases: ["нан"],
    kk: { name: "Бидай наны", desc: "Жоғары сұрыпты бидай ұнынан пісірілген жұмсақ жаңа нан." },
    ru: { name: "Пшеничный хлеб", desc: "Мягкий свежий хлеб из пшеничной муки высшего сорта." },
    en: { name: "Fresh Wheat Bread", desc: "Soft freshly baked wheat loaf made from premium flour." },
  },
  {
    kk: { name: "Ашытқылы нан", desc: "Бүгін таңертең піскен қол наны, табиғи ашытқымен." },
    ru: { name: "Хлеб на закваске", desc: "Ремесленный хлеб на натуральной закваске, испечён сегодня утром." },
    en: { name: "Country Sourdough Bread", desc: "Handmade country loaf baked this morning with natural starter." },
  },
  {
    aliases: ["круассан жиынтығы"],
    kk: { name: "Круассан жиынтығы (2 дана)", desc: "2 дана майлы круассан, дәмхананың кешкі партиясы." },
    ru: { name: "Набор круассанов (2 шт)", desc: "2 свежих сливочных круассана, вечерняя партия пекарни." },
    en: { name: "Butter Croissant Duo (2 pcs)", desc: "Two freshly baked butter croissants from today's bakery batch." },
  },
  {
    kk: { name: "Қаймақ President 20%", desc: "Қою табиғи қаймақ, 350 г." },
    ru: { name: "Сметана President 20%", desc: "Густая натуральная сметана, 350 г." },
    en: { name: "President 20% Sour Cream (350 g)", desc: "Rich, creamy natural sour cream, 350 g tub." },
  },
  {
    aliases: ["сүзбе эмиль 5% 180 г"],
    kk: { name: "Сүзбе Эмиль 5% (180 г)", desc: "Балғын сүзбе, салқын сөреде сақталған." },
    ru: { name: "Творог Эмиль 5% (180 г)", desc: "Свежий зернистый творог с охлаждаемой полки." },
    en: { name: "Emil 5% Cottage Cheese (180 g)", desc: "Fresh low-fat cottage cheese stored chilled." },
  },
];

const PRODUCT_LOOKUP = new Map();
for (const entry of PRODUCT_CATALOG_I18N) {
  for (const loc of ["kk", "ru", "en"]) {
    PRODUCT_LOOKUP.set(entry[loc].name.toLowerCase(), entry);
  }
  for (const alias of entry.aliases || []) {
    PRODUCT_LOOKUP.set(alias.toLowerCase(), entry);
  }
}

const CITY_I18N = {
  алматы: { kk: "Алматы", ru: "Алматы", en: "Almaty" },
  almaty: { kk: "Алматы", ru: "Алматы", en: "Almaty" },
  астана: { kk: "Астана", ru: "Астана", en: "Astana" },
  astana: { kk: "Астана", ru: "Астана", en: "Astana" },
  шымкент: { kk: "Шымкент", ru: "Шымкент", en: "Shymkent" },
  shymkent: { kk: "Шымкент", ru: "Шымкент", en: "Shymkent" },
};

const STORE_I18N = {
  "күнде нан & дәмхана": { kk: "Күнде нан & Дәмхана", ru: "Күнде нан & Пекарня", en: "Kunde Nan & Bakery" },
  "күнде нан & пекарня": { kk: "Күнде нан & Дәмхана", ru: "Күнде нан & Пекарня", en: "Kunde Nan & Bakery" },
  "kunde nan & bakery": { kk: "Күнде нан & Дәмхана", ru: "Күнде нан & Пекарня", en: "Kunde Nan & Bakery" },
  "ecofresh супермаркет": { kk: "EcoFresh Супермаркет", ru: "EcoFresh Супермаркет", en: "EcoFresh Supermarket" },
  "ecofresh supermarket": { kk: "EcoFresh Супермаркет", ru: "EcoFresh Супермаркет", en: "EcoFresh Supermarket" },
  "duken 24 эко-дүкен": { kk: "Duken 24 Эко-дүкен", ru: "Duken 24 Эко-маркет", en: "Duken 24 Eco Grocery" },
  "duken 24 эко-маркет": { kk: "Duken 24 Эко-дүкен", ru: "Duken 24 Эко-маркет", en: "Duken 24 Eco Grocery" },
  "duken 24 eco grocery": { kk: "Duken 24 Эко-дүкен", ru: "Duken 24 Эко-маркет", en: "Duken 24 Eco Grocery" },
  "фермаг": { kk: "Фермаг", ru: "Фермаг", en: "Fermag Farm Market" },
  "fermag farm market": { kk: "Фермаг", ru: "Фермаг", en: "Fermag Farm Market" },
};

export function localizeProductName(name) {
  if (!name) return "";
  const entry = PRODUCT_LOOKUP.get(String(name).trim().toLowerCase());
  return entry ? entry[currentLang].name : name;
}

export function localizeProductDesc(name, desc) {
  if (!desc) return "";
  const entry = PRODUCT_LOOKUP.get(String(name || "").trim().toLowerCase());
  return entry ? entry[currentLang].desc : desc;
}

export function localizeCategoryName(slug, fallback = "") {
  const key = String(slug || "").trim().toLowerCase();
  if (key && CATEGORY_CATALOG_I18N[key]) return CATEGORY_CATALOG_I18N[key][currentLang];
  return fallback;
}

export function localizeCity(city) {
  if (!city) return "";
  const entry = CITY_I18N[String(city).trim().toLowerCase()];
  return entry ? entry[currentLang] : city;
}

export function localizeStoreName(name) {
  if (!name) return "";
  const entry = STORE_I18N[String(name).trim().toLowerCase()];
  return entry ? entry[currentLang] : name;
}
