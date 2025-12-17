from __future__ import annotations

from dataclasses import dataclass
from typing import List, Dict
from django.shortcuts import render, get_object_or_404, redirect
from django.http import HttpResponseNotAllowed
from django.urls import reverse
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth import update_session_auth_hash

from .models import RentalListing, ListingPhoto, UserComment, Profile, Wish


@dataclass(frozen=True)
class Listing:
    id: str
    pk: int | None
    title: str
    price: int
    district: str
    metro: str
    location: str
    area: int
    rooms: int
    verified_owner: bool
    image: str


LISTINGS: List[Listing] = []

DISTRICTS = [
    "Chilonzor",
    "Mirabad",
    "Yunusabad",
    "Yakkasaroy",
    "Shayxontohur",
    "Olmazor",
]


def _lang(request) -> str:
    lang = request.GET.get("lang") or request.session.get("lang") or "en"
    if lang not in {"en", "uz", "ru"}:
        lang = "en"
    request.session["lang"] = lang
    return lang


def _texts(lang: str) -> Dict[str, str | Dict[str, tuple[str, str]]]:
    base = {
        "brand_sub": {
            "en": "Verified rentals",
            "uz": "Tasdiqlangan ijara",
            "ru": "Проверенная аренда",
        },
        "nav_home": {"en": "Home", "uz": "Bosh sahifa", "ru": "Главная"},
        "nav_rent": {"en": "Rent", "uz": "Ijara", "ru": "Аренда"},
        "nav_about": {"en": "About", "uz": "Haqida", "ru": "О нас"},
        "nav_wishlist": {"en": "Wishlist", "uz": "Saralanganlar", "ru": "Избранное"},
        "login": {"en": "Log in", "uz": "Kirish", "ru": "Войти"},
        "signup": {"en": "Sign up", "uz": "Ro'yxatdan o'tish", "ru": "Регистрация"},
        "logout": {"en": "Log out", "uz": "Chiqish", "ru": "Выйти"},
        "logged_in": {"en": "Signed in", "uz": "Kirdingiz", "ru": "Вы вошли"},
        "profile": {"en": "Profile", "uz": "Profil", "ru": "Профиль"},
        "dashboard": {"en": "Dashboard", "uz": "Kabinet", "ru": "Кабинет"},
        "my_listings": {"en": "My listings", "uz": "Mening e'lonlarim", "ru": "Мои объявления"},
        "saved": {"en": "Saved", "uz": "Saqlanganlar", "ru": "Сохраненные"},
        "post": {"en": "Post a listing", "uz": "E'lon joylash", "ru": "Разместить объявление"},
        "post_kicker": {"en": "List your home", "uz": "Uyingizni joylang", "ru": "Разместите свою недвижимость"},
        "post_page_title": {
            "en": "Share your home with verified renters",
            "uz": "Tasdiqlangan ijarachilar bilan uyingizni ulashing",
            "ru": "Поделитесь домом с проверенными арендаторами",
        },
        "post_page_sub": {
            "en": "No brokers, no hassle. Publish your place in minutes and reach serious tenants.",
            "uz": "Vositasiz va ortiqcha ovoragarchiliksiz. Uyingizni bir necha daqiqada joylang.",
            "ru": "Без посредников и суеты. Опубликуйте объект за несколько минут и получите серьезные заявки.",
        },
        "auth_title_login": {
            "en": "Sign in to HomeRentUz",
            "uz": "HomeRentUz hisobiga kiring",
            "ru": "Войдите в HomeRentUz",
        },
        "auth_sub_login": {
            "en": "Access saved searches, message owners, and book faster.",
            "uz": "Saqlangan qidiruvlar va egalarga xabarlar uchun hisobingizga kiring.",
            "ru": "Получайте доступ к сохранённым поискам и пишите владельцам быстрее.",
        },
        "auth_title_signup": {
            "en": "Create your HomeRentUz account",
            "uz": "HomeRentUz hisobingizni yarating",
            "ru": "Создайте аккаунт HomeRentUz",
        },
        "auth_sub_signup": {
            "en": "Register to post listings, chat with verified owners, and sync favourites.",
            "uz": "E'lon joylash, tasdiqlangan egalarga yozish va saralanganlarni saqlash uchun ro'yxatdan o'ting.",
            "ru": "Регистрируйтесь, чтобы размещать объявления, писать проверенным владельцам и сохранять избранное.",
        },
        "auth_email": {"en": "Email", "uz": "Email", "ru": "Email"},
        "auth_email_placeholder": {
            "en": "you@example.com",
            "uz": "siz@example.com",
            "ru": "you@example.com",
        },
        "auth_password": {"en": "Password", "uz": "Parol", "ru": "Пароль"},
        "auth_password_confirm": {
            "en": "Confirm password",
            "uz": "Parolni tasdiqlang",
            "ru": "Подтвердите пароль",
        },
        "auth_remember": {
            "en": "Keep me signed in",
            "uz": "Tizimda qolish",
            "ru": "Оставаться в системе",
        },
        "auth_forgot": {
            "en": "Forgot password?",
            "uz": "Parolni unutdingizmi?",
            "ru": "Забыли пароль?",
        },
        "auth_submit_login": {"en": "Log in", "uz": "Kirish", "ru": "Войти"},
        "auth_submit_signup": {
            "en": "Create account",
            "uz": "Hisob yaratish",
            "ru": "Создать аккаунт",
        },
        "auth_or": {"en": "or continue with", "uz": "yoki shu orqali kirish", "ru": "или войдите через"},
        "auth_continue_google": {
            "en": "Continue with Google",
            "uz": "Google orqali kirish",
            "ru": "Войти через Google",
        },
        "auth_alt_signup": {
            "en": "New here? Create an account.",
            "uz": "Yangi foydalanuvchi? Hisob yarating.",
            "ru": "Впервые здесь? Создайте аккаунт.",
        },
        "auth_alt_login": {
            "en": "Already have an account?",
            "uz": "Hisobingiz bormi?",
            "ru": "Уже есть аккаунт?",
        },
        "auth_perk_secure": {
            "en": "Secure, broker-free rentals",
            "uz": "Xavfsiz va brokersiz ijara",
            "ru": "Безопасная аренда без брокеров",
        },
        "auth_perk_post": {
            "en": "Post listings with owner verification",
            "uz": "E'lonlarni egasi tasdig'i bilan joylash",
            "ru": "Публикуйте объявления с проверкой владельца",
        },
        "auth_perk_sync": {
            "en": "Sync favourites across devices",
            "uz": "Saralanganlarni qurilmalar bo'yicha sinxronlang",
            "ru": "Синхронизируйте избранное на всех устройствах",
        },
        "my_listings_title": {
            "en": "Your listings dashboard",
            "uz": "E'lonlaringiz kabineti",
            "ru": "Кабинет ваших объявлений",
        },
        "my_listings_sub": {
            "en": "Track status, edit details, and see what renters see.",
            "uz": "Statusni kuzating, tafsilotlarni tahrirlang va ijarachilar ko‘rayotganini biling.",
            "ru": "Следите за статусом, редактируйте детали и смотрите, что видят арендаторы.",
        },
        "my_listings_empty": {
            "en": "You have not posted any listings yet.",
            "uz": "Hali e'lon joylamagansiz.",
            "ru": "Вы ещё не разместили объявления.",
        },
        "my_listings_cta": {
            "en": "Post your first listing",
            "uz": "Birinchi e'lonni joylash",
            "ru": "Разместить первое объявление",
        },
        "my_listings_status": {
            "en": "Status",
            "uz": "Status",
            "ru": "Статус",
        },
        "my_listings_price": {
            "en": "Price",
            "uz": "Narx",
            "ru": "Цена",
        },
        "my_listings_updated": {
            "en": "Updated",
            "uz": "Yangilangan",
            "ru": "Обновлено",
        },
        "wishlist_title": {"en": "Saved homes", "uz": "Saqlangan uylar", "ru": "Сохранённые дома"},
        "wishlist_empty": {
            "en": "You have no saved homes yet.",
            "uz": "Hozircha saqlangan uylar yo‘q.",
            "ru": "У вас пока нет сохранённых объявлений.",
        },
        "save": {"en": "Save", "uz": "Saqlash", "ru": "Сохранить"},
        "saved": {"en": "Saved", "uz": "Saqlangan", "ru": "Сохранено"},
        "post_highlight_fast": {
            "en": "Takes under 3 minutes",
            "uz": "3 daqiqadan kam vaqt oladi",
            "ru": "Менее 3 минут на заполнение",
        },
        "post_highlight_secure": {
            "en": "Secure owner verification",
            "uz": "Ega tasdig'i bilan xavfsiz",
            "ru": "Безопасная проверка собственника",
        },
        "post_highlight_free": {
            "en": "Free to publish",
            "uz": "Bepul e'lon",
            "ru": "Размещение бесплатно",
        },
        "post_form_title": {
            "en": "Add your listing details",
            "uz": "E'lon tafsilotlarini kiriting",
            "ru": "Добавьте детали объявления",
        },
        "post_form_sub": {
            "en": "Clear details help renters trust and book faster.",
            "uz": "Aniq ma'lumot ijarachilarga tezroq tanlashga yordam beradi.",
            "ru": "Подробная информация помогает арендаторам принять решение быстрее.",
        },
        "post_field_title": {"en": "Listing title", "uz": "E'lon sarlavhasi", "ru": "Заголовок объявления"},
        "post_field_desc": {"en": "Description", "uz": "Tavsif", "ru": "Описание"},
        "post_field_district": {"en": "District", "uz": "Tuman", "ru": "Район"},
        "post_field_metro": {
            "en": "Nearest metro (optional)",
            "uz": "Yaqin metro (ixtiyoriy)",
            "ru": "Ближайшее метро (по желанию)",
        },
        "post_field_location": {
            "en": "Location (link or address)",
            "uz": "Lokatsiya (manzil yoki havola)",
            "ru": "Локация (адрес или ссылка)",
        },
        "post_field_price": {"en": "Monthly price (USD)", "uz": "Oylik narx (USD)", "ru": "Стоимость в месяц (USD)"},
        "post_field_rooms": {"en": "Rooms", "uz": "Xonalar soni", "ru": "Количество комнат"},
        "post_field_area": {"en": "Area (m2)", "uz": "Maydon (m2)", "ru": "Площадь (м2)"},
        "post_field_contact": {"en": "Contact phone or Telegram", "uz": "Telefon yoki Telegram", "ru": "Телефон или Telegram"},
        "post_field_email": {"en": "Email (optional)", "uz": "Email (ixtiyoriy)", "ru": "Email (по желанию)"},
        "post_field_photos": {"en": "Photos", "uz": "Fotolar", "ru": "Фото"},
        "post_photos_hint": {
            "en": "Upload up to 5 images (JPG, PNG).",
            "uz": "5 tagacha rasm yuklang (JPG, PNG).",
            "ru": "Загрузите до 5 изображений (JPG, PNG).",
        },
        "post_upload_or": {"en": "or", "uz": "yoki", "ru": "или"},
        "post_upload_btn": {"en": "Upload files", "uz": "Fayl yuklash", "ru": "Загрузить файлы"},
        "post_submit": {"en": "Publish listing", "uz": "E'lonni joylash", "ru": "Опубликовать"},
        "post_success": {
            "en": "Thanks! We will verify and publish shortly.",
            "uz": "Rahmat! Tez orada tekshirib e'lon qilamiz.",
            "ru": "Спасибо! Скоро проверим и опубликуем.",
        },
        "post_response_time": {"en": "We reply within 1 hour", "uz": "1 soat ichida javob beramiz", "ru": "Отвечаем в течение 1 часа"},
        "post_side_title": {"en": "What happens next?", "uz": "Keyin nima bo'ladi?", "ru": "Что дальше?"},
        "post_side_steps": {
            "en": ("Verification call", "Photo quality check", "Listing goes live"),
            "uz": ("Qisqa tasdiqlash qo'ng'irog'i", "Foto sifatini tekshirish", "E'lon jonlanadi"),
            "ru": ("Короткий звонок для проверки", "Проверяем качество фото", "Объявление становится активным"),
        },
        "hero_title": {
            "en": "Find verified rental homes in Tashkent — no brokers.",
            "uz": "Toshkentda tasdiqlangan ijara uylarini toping — vositachilarsiz.",
            "ru": "Найдите проверенное жильё в Ташкенте — без посредников.",
        },
        "hero_sub": {
            "en": "All listings are from verified owners. No middlemen. No scam.",
            "uz": "Barcha eʼlonlar tasdiqlangan egalardan. Vositachilar yo‘q. Firib yo‘q.",
            "ru": "Все объявления от проверенных владельцев. Без посредников. Без обмана.",
        },
        "view_rentals": {"en": "View rentals", "uz": "Ijaralarni ko‘rish", "ru": "Смотреть аренду"},
        "learn_more": {"en": "Learn more", "uz": "Batafsil", "ru": "Узнать больше"},
        "how_title": {"en": "How It Works", "uz": "Qanday ishlaydi", "ru": "Как это работает"},
        "how_sub": {
            "en": "Three simple steps to find your perfect home in Tashkent",
            "uz": "Toshkentda mukammal uyni topishning 3 qadam",
            "ru": "Три простых шага, чтобы найти жильё в Ташкенте",
        },
        "step1_title": {"en": "Search the ideal home", "uz": "Ideal uy qidiring", "ru": "Найдите идеальное жильё"},
        "step1_text": {
            "en": "Filter and browse listings by location, price, and amenities. All listings are verified.",
            "uz": "Joylashuv, narx va qulayliklar bo‘yicha filtrlab ko‘ring. Hamma eʼlonlar tasdiqlangan.",
            "ru": "Фильтруйте по локации, цене и удобствам. Все объявления проверены.",
        },
        "step2_title": {
            "en": "Contact verified owner",
            "uz": "Tasdiqlangan egasi bilan bog‘laning",
            "ru": "Свяжитесь с проверенным владельцем",
        },
        "step2_text": {
            "en": "No brokers involved. Chat directly with property owners through our secure platform.",
            "uz": "Brokerlarsiz. Platformamizda egalar bilan bevosita yozishing.",
            "ru": "Без брокеров. Общайтесь напрямую с владельцами через платформу.",
        },
        "step3_title": {
            "en": "Sign an agreement safely",
            "uz": "Shartnomani xavfsiz imzolang",
            "ru": "Подписывайте договор безопасно",
        },
        "step3_text": {
            "en": "Download our contract template to protect your rental. Safe and legal documentation.",
            "uz": "Ijara himoyasi uchun shartnoma shablonini yuklab oling. Xavfsiz va qonuniy.",
            "ru": "Скачайте наш шаблон договора. Безопасно и законно.",
        },
        "why_title": {"en": "Why No Broker?", "uz": "Nega brokerlarsiz?", "ru": "Почему без брокеров?"},
        "why_sub": {
            "en": "Save money and time by connecting directly with property owners",
            "uz": "To‘g‘ridan-to‘g‘ri egalar bilan bog‘lanib vaqt va pul tejang",
            "ru": "Экономьте время и деньги, связываясь напрямую с владельцами",
        },
        "with_brokers": {"en": "With Brokers", "uz": "Brokerlar bilan", "ru": "С брокерами"},
        "with_platform": {"en": "With Our Platform", "uz": "Bizning platformada", "ru": "С нашей платформой"},
        "why_items": {
            "commission": {
                "en": ("50% commission fee", "Pay half month's rent just to get a listing"),
                "uz": ("50% komissiya", "Eʼlon olish uchun yarim oylik ijara to‘lovi"),
                "ru": ("50% комиссия", "Полмесяца аренды только за объявление"),
            },
            "fake_photos": {
                "en": ("Often fake photos", "What you see isn't always what you get"),
                "uz": ("Ko‘pincha soxta suratlar", "Ko‘rganingiz har doim ham haqiqat emas"),
                "ru": ("Часто фейковые фото", "То, что видите, не всегда реальность"),
            },
            "no_contract": {
                "en": ("No official contract", "Limited legal protection for your rental"),
                "uz": ("Rasmiy shartnoma yo‘q", "Ijarangiz huquqiy himoyasiz qoladi"),
                "ru": ("Нет договора", "Мало юридической защиты аренды"),
            },
            "service_fee": {
                "en": ("Small service fee only", "Pay just 5% — save thousands on commission"),
                "uz": ("Faqat kichik xizmat haqi", "Atigi 5% — katta komissiyalardan holi"),
                "ru": ("Только небольшая комиссия", "Всего 5% — экономия на брокерах"),
            },
            "verified": {
                "en": ("Verified owners and documents", "Every owner and photo is verified by our team"),
                "uz": ("Tasdiqlangan egalari va hujjatlar", "Har bir ega va surat jamoamiz tomonidan tekshiriladi"),
                "ru": ("Проверенные владельцы и фото", "Каждый владелец и фото проверены командой"),
            },
            "safe_comm": {
                "en": ("Safe communication and reviews", "Legal contract templates and user reviews"),
                "uz": ("Xavfsiz aloqa va sharhlar", "Huquqiy shartnoma shablonlari va foydalanuvchi sharhlari"),
                "ru": ("Безопасное общение и отзывы", "Шаблоны договоров и отзывы пользователей"),
            },
        },
        "popular_title": {
            "en": "Popular Listings",
            "uz": "Ommabop eʼlonlar",
            "ru": "Популярные объявления",
        },
        "popular_sub": {
            "en": "Browse our most popular verified apartments in Tashkent",
            "uz": "Toshkentdagi eng mashhur tasdiqlangan kvartiralar",
            "ru": "Самые популярные проверенные квартиры в Ташкенте",
        },
        "testimonials_title": {
            "en": "What Our Users Say",
            "uz": "Foydalanuvchilar fikri",
            "ru": "Что говорят пользователи",
        },
        "testimonials_sub": {
            "en": "Thousands of happy renters have found their homes through our platform",
            "uz": "Minglab ijarachilar uyini platformamiz orqali topdi",
            "ru": "Тысячи арендаторов нашли жильё через нашу платформу",
        },
        "feedback_title": {
            "en": "Share your experience",
            "uz": "Tajribangizni bo‘lishing",
            "ru": "Поделитесь своим опытом",
        },
        "feedback_sub": {
            "en": "Leave a quick comment to help other renters make confident choices.",
            "uz": "Boshqalarga yordam bo‘lish uchun qisqa sharh qoldiring.",
            "ru": "Оставьте короткий комментарий, чтобы помочь другим арендаторам.",
        },
        "comment_name_label": {
            "en": "Name (optional)",
            "uz": "Ism (ixtiyoriy)",
            "ru": "Имя (необязательно)",
        },
        "comment_message_label": {
            "en": "Your comment",
            "uz": "Fikringiz",
            "ru": "Ваш комментарий",
        },
        "comment_placeholder": {
            "en": "Share your experience with HomeRentUz...",
            "uz": "HomeRentUz haqidagi tajribangizni yozib qoldiring...",
            "ru": "Расскажите о своем опыте с HomeRentUz...",
        },
        "comment_submit": {
            "en": "Send comment",
            "uz": "Fikr yuborish",
            "ru": "Отправить комментарий",
        },
        "comment_success": {
            "en": "Thanks! Your comment has been received.",
            "uz": "Rahmat! Fikringiz qabul qilindi.",
            "ru": "Спасибо! Ваш комментарий получен.",
        },
        "comment_error": {
            "en": "Please add a short comment (at least 5 characters).",
            "uz": "Iltimos, kamida 5 ta belgidan iborat fikr qoldiring.",
            "ru": "Пожалуйста, оставьте комментарий не короче 5 символов.",
        },
        "recent_comments": {
            "en": "Latest comments",
            "uz": "So‘nggi sharhlar",
            "ru": "Последние комментарии",
        },
        "no_comments": {
            "en": "No comments yet. Be the first to share yours!",
            "uz": "Hozircha sharh yo‘q. Birinchi bo‘lib fikr qoldiring!",
            "ru": "Комментариев пока нет. Оставьте первый!",
        },
        "anonymous_user": {"en": "Anonymous", "uz": "Anonim", "ru": "Аноним"},
        "cta_title": {
            "en": "Ready to Find Your Home?",
            "uz": "Uy topishga tayyormisiz?",
            "ru": "Готовы найти жильё?",
        },
        "cta_body": {
            "en": "Join thousands of satisfied renters who found their perfect home without paying broker fees.",
            "uz": "Vositasiz to‘lovsiz uy topgan minglab ijarachilarga qo‘shiling.",
            "ru": "Присоединяйтесь к тысячам арендаторов, нашедших жильё без комиссий.",
        },
        "browse_listings": {
            "en": "Browse Listings",
            "uz": "Eʼlonlarni ko‘rish",
            "ru": "Смотреть объявления",
        },
        "location_label": {"en": "Location", "uz": "Lokatsiya", "ru": "Локация"},
        "filters_title": {"en": "Filters", "uz": "Filtrlar", "ru": "Фильтры"},
        "filters_sub": {"en": "Refine your search", "uz": "Qidiruvni aniqlang", "ru": "Уточните поиск"},
        "district": {"en": "District", "uz": "Tuman", "ru": "Район"},
        "all_districts": {"en": "All districts", "uz": "Barcha tumanlar", "ru": "Все районы"},
        "price_range": {"en": "Price Range", "uz": "Narx oralig‘i", "ru": "Диапазон цен"},
        "rooms": {"en": "Rooms", "uz": "Xonalar", "ru": "Комнаты"},
        "only_verified": {
            "en": "Only verified owners",
            "uz": "Faqat tasdiqlangan egalari",
            "ru": "Только проверенные владельцы",
        },
        "apply_filters": {"en": "Apply Filters", "uz": "Filtrlarni qo‘llash", "ru": "Применить фильтры"},
        "available_title": {
            "en": "Available Rentals in Tashkent",
            "uz": "Toshkentdagi mavjud ijaralar",
            "ru": "Доступная аренда в Ташкенте",
        },
        "available_sub": {
            "en": "Browse verified rental apartments across Tashkent districts",
            "uz": "Toshkent tumanlaridagi tasdiqlangan ijaralarni ko‘ring",
            "ru": "Смотрите проверенные квартиры по районам Ташкента",
        },
        "no_results": {
            "en": "No listings match your filters right now. Try adjusting the price or district.",
            "uz": "Hozircha mos eʼlonlar yo‘q. Narx yoki tumanni o‘zgartirib ko‘ring.",
            "ru": "Нет объявлений по заданным фильтрам. Попробуйте изменить цену или район.",
        },
        "about_title": {"en": "About HomeRentUz", "uz": "HomeRentUz haqida", "ru": "О HomeRentUz"},
        "about_body": {
            "en": (
                "HomeRentUz helps users find affordable and verified rental homes in Tashkent. "
                "No brokers, no fake listings. All owners are verified by the platform."
            ),
            "uz": (
                "HomeRentUz foydalanuvchilarga Toshkentda arzon va tasdiqlangan uylarni topishda yordam beradi. "
                "Brokerlar va soxta eʼlonlarsiz. Hamma egalari tekshirilgan."
            ),
            "ru": (
                "HomeRentUz помогает найти доступное и проверенное жильё в Ташкенте. "
                "Без брокеров и фейковых объявлений. Все владельцы проверены."
            ),
        },
        "mission_title": {"en": "Our Mission", "uz": "Bizning maqsad", "ru": "Наша миссия"},
        "mission_body": {
            "en": (
                "To make rental housing in Tashkent transparent, accessible, and affordable for everyone "
                "by removing unnecessary intermediaries and building trust through verification."
            ),
            "uz": (
                "Toshkentda ijarani shaffof, qulay va hamyonbop qilish — ortiqcha vositachilarsiz, "
                "tasdiqlash orqali ishonch yaratish."
            ),
            "ru": (
                "Сделать аренду в Ташкенте прозрачной, доступной и недорогой — убрав посредников и "
                "строя доверие через проверку."
            ),
        },
        "benefit_nb": {"en": "No Brokers", "uz": "Brokerlar yo‘q", "ru": "Без брокеров"},
        "benefit_nb_text": {
            "en": "Connect directly with property owners. No middlemen, no extra fees. Save money and time.",
            "uz": "Egalari bilan bevosita bog‘laning. Vositachisiz va ortiqcha to‘lovisiz. Vaqt va pul tejaladi.",
            "ru": "Связывайтесь напрямую с владельцами. Без посредников и переплат. Экономия времени и денег.",
        },
        "benefit_vo": {"en": "Verified Owners", "uz": "Tasdiqlangan egalari", "ru": "Проверенные владельцы"},
        "benefit_vo_text": {
            "en": "Every property owner is verified by our team. All documents and photos are checked.",
            "uz": "Har bir uy egasi jamoamiz tomonidan tekshiriladi. Hujjatlar va suratlar ko‘rib chiqiladi.",
            "ru": "Каждый владелец проверен нашей командой. Документы и фото проверены.",
        },
        "benefit_sc": {"en": "Safe Communication", "uz": "Xavfsiz aloqa", "ru": "Безопасное общение"},
        "benefit_sc_text": {
            "en": "Chat securely with owners. Leave reviews and ratings to help the community.",
            "uz": "Egalari bilan xavfsiz yozishing. Hamjamiyatga yordam uchun sharh va baho qoldiring.",
            "ru": "Общайтесь с владельцами безопасно. Оставляйте отзывы и оценки для сообщества.",
        },
        "stat_listings": {"en": "Verified Listings", "uz": "Tasdiqlangan eʼlonlar", "ru": "Проверенные объявления"},
        "stat_renters": {"en": "Happy Renters", "uz": "Mamnun ijarachilar", "ru": "Довольные арендаторы"},
        "stat_owners": {"en": "Verified Owners", "uz": "Tasdiqlangan egalari", "ru": "Проверенные владельцы"},
        "footer_copy": {
            "en": "Find your perfect home in Tashkent without brokers. Verified owners, real prices, safe rentals.",
            "uz": "Toshkentda brokersiz ideal uy toping. Tasdiqlangan egalari, haqqoniy narxlar, xavfsiz ijara.",
            "ru": "Найдите жильё в Ташкенте без брокеров. Проверенные владельцы, реальные цены, безопасная аренда.",
        },
        "footer_about": {"en": "About", "uz": "Haqida", "ru": "О нас"},
        "footer_blog": {"en": "Blog", "uz": "Blog", "ru": "Блог"},
        "footer_faq": {"en": "FAQ", "uz": "FAQ", "ru": "FAQ"},
        "footer_privacy": {"en": "Privacy policy", "uz": "Maxfiylik siyosati", "ru": "Политика конфиденциальности"},
        "footer_terms": {"en": "Terms of service", "uz": "Foydalanish shartlari", "ru": "Пользовательское соглашение"},
        "footer_agreement": {"en": "Agreement template", "uz": "Shartnoma shabloni", "ru": "Шаблон договора"},
        "footer_contact": {"en": "Contact", "uz": "Aloqa", "ru": "Контакты"},
        "footer_rights": {"en": "All rights reserved.", "uz": "Barcha huquqlar himoyalangan.", "ru": "Все права защищены."},
        "footer_made": {"en": "Made for Tashkent with", "uz": "Toshkent uchun yaratilgan", "ru": "Сделано для Ташкента с"},
    }
    resolved: Dict[str, str | Dict[str, tuple[str, str]]] = {}
    for key, value in base.items():
        if key == "why_items":
            items: Dict[str, tuple[str, str]] = {}
            for item_key, item_value in value.items():  # type: ignore[arg-type]
                title, subtitle = item_value.get(lang, item_value.get("en", ("", "")))
                items[item_key] = (title, subtitle)
            resolved[key] = items
        elif isinstance(value, dict):
            resolved[key] = value.get(lang, value.get("en", ""))
        else:
            resolved[key] = value  # pragma: no cover
    return resolved


def _comment_context(request, lang: str):
    submitted = False
    error = ""
    if request.method == "POST" and request.POST.get("comment_form"):
        name = (request.POST.get("name", "") or "").strip()[:80]
        message = (request.POST.get("message", "") or "").strip()
        if len(message) < 5:
            error = _translate(lang, "comment_error")
        else:
            UserComment.objects.create(name=name, message=message[:1200])
            submitted = True
    comments = list(UserComment.objects.order_by("-created_at")[:8])
    return comments, submitted, error


def _translate(lang: str, key: str) -> str:
    values = _texts(lang).get(key)
    if isinstance(values, str):
        return values
    return ""


def _model_to_listing(item: RentalListing) -> Listing:
    metro = item.metro or "Metro yaqinida"
    location = item.location or ""
    return Listing(
        id=str(item.pk),
        pk=item.pk,
        title=item.title,
        price=item.price,
        district=item.district,
        metro=metro,
        location=location,
        area=item.area,
        rooms=item.rooms,
        verified_owner=item.verified_owner,
        image=item.main_image,
    )


def _contact_info(raw: str) -> dict[str, str]:
    """
    Decide whether contact is phone or Telegram and return link + label.
    """
    value = (raw or "").strip()
    if not value:
        return {"type": "none", "label": "", "href": ""}

    lower = value.lower()
    is_telegram = (
        value.startswith("@")
        or "t.me/" in lower
        or lower.startswith("tg://")
        or "telegram.me/" in lower
    )

    if is_telegram:
        username = value.lstrip("@")
        href = value
        if not lower.startswith("http") and not lower.startswith("tg://"):
            href = f"https://t.me/{username}"
        label = f"@{username}" if not value.startswith("@") else value
        return {"type": "telegram", "label": label, "href": href}

    digits = "".join(ch for ch in value if ch.isdigit() or ch == "+")
    href = f"tel:{digits or value}"
    return {"type": "phone", "label": value, "href": href}


def _approved_listings():
    approved = RentalListing.objects.filter(status=RentalListing.STATUS_ACCEPTED)
    return [_model_to_listing(item) for item in approved]


def _wished_ids(user) -> set[int]:
    if user.is_authenticated:
        return set(Wish.objects.filter(user=user).values_list("listing_id", flat=True))
    return set()


def _filter_listings(request):
    district = request.GET.get("district", "")
    min_price = request.GET.get("minPrice")
    max_price = request.GET.get("maxPrice")
    rooms = request.GET.get("rooms")
    verified_only = request.GET.get("verifiedOnly") == "on"

    filtered = LISTINGS + _approved_listings()

    if district:
        filtered = [l for l in filtered if l.district.lower() == district.lower()]

    if min_price:
        try:
            min_p = int(min_price)
            filtered = [l for l in filtered if l.price >= min_p]
        except ValueError:
            pass

    if max_price:
        try:
            max_p = int(max_price)
            filtered = [l for l in filtered if l.price <= max_p]
        except ValueError:
            pass

    if rooms:
        try:
            room_count = int(rooms)
            filtered = [l for l in filtered if l.rooms >= room_count]
        except ValueError:
            pass

    if verified_only:
        filtered = [l for l in filtered if l.verified_owner]

    filters = {
        "district": district,
        "min_price": min_price or "",
        "max_price": max_price or "",
        "rooms": rooms or "",
        "verified_only": verified_only,
    }
    return filtered, filters


def home(request):
    lang = _lang(request)
    popular = (_approved_listings() + LISTINGS)[:3]
    wished_ids = _wished_ids(request.user)
    stats = _build_stats()
    comments, comment_submitted, comment_error = _comment_context(request, lang)
    context = {
        "lang": lang,
        "lang_query": f"?lang={lang}",
        "path": request.path,
        "t": _texts(lang),
        "popular": popular,
        "wished_ids": wished_ids,
        "stats": stats,
        "comments": comments,
        "comment_submitted": comment_submitted,
        "comment_error": comment_error,
    }
    return render(request, "home.html", context)


def rent(request):
    lang = _lang(request)
    filtered, filters = _filter_listings(request)
    wished_ids = _wished_ids(request.user)
    context = {
        "lang": lang,
        "lang_query": f"?lang={lang}",
        "path": request.path,
        "t": _texts(lang),
        "listings": filtered,
        "total": len(filtered),
        "filters": filters,
        "districts": DISTRICTS,
        "wished_ids": wished_ids,
    }
    return render(request, "rent.html", context)


def listing_detail(request, pk: int):
    lang = _lang(request)
    listing_obj = get_object_or_404(
        RentalListing, pk=pk, status=RentalListing.STATUS_ACCEPTED
    )
    listing = _model_to_listing(listing_obj)
    photos = [p.display_url for p in listing_obj.photos.all()]
    if not photos and listing.image:
        photos = [listing.image]
    contact_info = _contact_info(listing_obj.contact)
    context = {
        "lang": lang,
        "lang_query": f"?lang={lang}",
        "path": request.path,
        "t": _texts(lang),
        "listing": listing,
        "description": listing_obj.description,
        "contact": listing_obj.contact,
        "contact_info": contact_info,
        "email": listing_obj.email,
        "photos": photos,
    }
    return render(request, "listing_detail.html", context)


def about(request):
    lang = _lang(request)
    stats = _build_stats()
    comments, comment_submitted, comment_error = _comment_context(request, lang)
    context = {
        "lang": lang,
        "lang_query": f"?lang={lang}",
        "path": request.path,
        "t": _texts(lang),
        "stats": stats,
        "comments": comments,
        "comment_submitted": comment_submitted,
        "comment_error": comment_error,
    }
    return render(request, "about.html", context)


@login_required
def wishlist(request):
    lang = _lang(request)
    wished_ids = _wished_ids(request.user)
    wished_items = (
        Wish.objects.filter(user=request.user)
        .select_related("listing")
        .order_by("-created_at")
    )
    listings: list[Listing] = []
    for wish in wished_items:
        if wish.listing_id:
            listings.append(_model_to_listing(wish.listing))

    context = {
        "lang": lang,
        "lang_query": f"?lang={lang}",
        "path": request.path,
        "t": _texts(lang),
        "listings": listings,
        "wished_ids": wished_ids,
    }
    return render(request, "wishlist.html", context)


@login_required
def toggle_wish(request, pk: int):
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    listing = get_object_or_404(RentalListing, pk=pk, status=RentalListing.STATUS_ACCEPTED)
    wish, created = Wish.objects.get_or_create(user=request.user, listing=listing)
    if not created:
        wish.delete()
    return redirect(request.META.get("HTTP_REFERER") or reverse("wishlist"))


@login_required
def my_listings(request):
    lang = _lang(request)
    user_email = (request.user.email or "").strip()
    listings_qs = RentalListing.objects.none()
    if user_email:
        listings_qs = RentalListing.objects.filter(email__iexact=user_email)
    listings = []
    for item in listings_qs.order_by("-created_at"):
        listings.append(
            {
                "id": item.pk,
                "title": item.title,
                "price": item.price,
                "district": item.district,
                "status": item.get_status_display(),
                "updated": item.created_at,
                "main_image": item.main_image,
            }
        )
    profile, _ = Profile.objects.get_or_create(user=request.user)
    password_form = PasswordChangeForm(user=request.user)
    password_success = False
    avatar_success = False
    avatar_error = ""

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "change_password":
            password_form = PasswordChangeForm(user=request.user, data=request.POST)
            if password_form.is_valid():
                password_form.save()
                update_session_auth_hash(request, password_form.user)
                password_success = True
        elif action == "upload_avatar":
            avatar = request.FILES.get("avatar")
            if avatar:
                profile.avatar = avatar
                profile.save()
                avatar_success = True
            else:
                avatar_error = "Fayl tanlang."

    context = {
        "lang": lang,
        "lang_query": f"?lang={lang}",
        "path": request.path,
        "t": _texts(lang),
        "listings": listings,
        "profile": profile,
        "password_form": password_form,
        "password_success": password_success,
        "avatar_success": avatar_success,
        "avatar_error": avatar_error,
    }
    return render(request, "my_listings.html", context)


def post_listing(request):
    lang = _lang(request)
    form_data = request.POST.dict() if request.method == "POST" else {}
    uploaded_files = request.FILES.getlist("photo_files") if request.method == "POST" else []
    file_payloads: list[dict[str, str | bytes]] = []
    submitted = False

    if request.method == "POST":
        # Read uploaded files into memory once so we can store bytes in DB
        for file in uploaded_files[:5]:
            content = file.read()
            if not content:
                continue
            file_payloads.append(
                {
                    "data": content,
                    "content_type": getattr(file, "content_type", "") or "application/octet-stream",
                    "name": getattr(file, "name", "") or "",
                }
            )

        def _to_int(value, default=0):
            try:
                return int(value)
            except (TypeError, ValueError):
                return default

        listing = RentalListing.objects.create(
            title=form_data.get("title", "").strip(),
            district=form_data.get("district", "").strip(),
            metro=form_data.get("metro", "").strip(),
            location=form_data.get("location", "").strip(),
            price=_to_int(form_data.get("price"), 0),
            area=_to_int(form_data.get("area"), 0),
            rooms=_to_int(form_data.get("rooms"), 1),
            photo_data=file_payloads[0]["data"] if file_payloads else None,
            photo_content_type=file_payloads[0]["content_type"] if file_payloads else "",
            photo_name=file_payloads[0]["name"] if file_payloads else "",
            photo_url="",
            description=form_data.get("description", "").strip(),
            contact=form_data.get("contact", "").strip(),
            email=form_data.get("email", "").strip(),
            verified_owner=False,
            status=RentalListing.STATUS_PENDING,
        )
        # Save uploaded photos and URLs, limit total to 5
        photos_to_create = []
        for payload in file_payloads:
            photos_to_create.append(
                ListingPhoto(
                    listing=listing,
                    image_data=payload["data"],
                    image_content_type=payload["content_type"],
                    image_name=payload["name"],
                )
            )
        if photos_to_create:
            ListingPhoto.objects.bulk_create(photos_to_create[:5])
        submitted = True

    context = {
        "lang": lang,
        "lang_query": f"?lang={lang}",
        "path": request.path,
        "t": _texts(lang),
        "submitted": submitted,
        "form_data": form_data,
        "uploaded_files": [f.name for f in uploaded_files],
        "districts": DISTRICTS,
    }
    return render(request, "post_listing.html", context)


def _build_stats():
    approved_qs = RentalListing.objects.filter(status=RentalListing.STATUS_ACCEPTED)
    approved_count = approved_qs.count()
    verified_count = len([l for l in LISTINGS if l.verified_owner]) + approved_qs.filter(
        verified_owner=True
    ).count()
    total_listings = len(LISTINGS) + approved_count
    verified_percent = round(verified_count / total_listings * 100) if total_listings else 0
    return {
        "verified_listings": total_listings,
        "happy_renters": 5000,
        "verified_owners_percent": verified_percent,
    }
