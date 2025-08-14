import streamlit as st
import requests
import random
from io import BytesIO
import urllib.parse
import json

# gTTS אינו זמין תמיד בסביבת ההרצה (למשל בעת עבודה ללא חיבור לרשת).
# ננסה לייבא אותו, ואם לא נצליח נשתמש ב-Web Speech API של הדפדפן.
try:  # pragma: no cover - תלוי בסביבה
    from gtts import gTTS
    GTTS_AVAILABLE = True
except Exception:  # pragma: no cover - גיבוי כאשר החבילה אינה מותקנת
    GTTS_AVAILABLE = False

# שימוש ב-Unsplash להורדת תמונות אמיתיות אם יש מפתח, אחרת אימוג'י
UNSPLASH_ACCESS_KEY = st.secrets["UNSPLASH_KEY"] if "UNSPLASH_KEY" in st.secrets else None


def fetch_image(query: str) -> str:
    """מחזיר HTML לתמונה או אימוג'י לפי מילת החיפוש."""
    if not UNSPLASH_ACCESS_KEY:
        emoji_dict = {
            "כלב": "🐕", "חתול": "🐱", "ארנב": "🐰", "צפרדע": "🐸",
            "תפוח": "🍎", "בננה": "🍌", "עגבניה": "🍅", "מלפפון": "🥒",
            "מכונית": "🚗", "אופניים": "🚲", "מטוס": "✈️", "סירה": "⛵",
            "ירושלים": "🕍", "תל אביב": "🏙️", "חיפה": "🌆", "ים המלח": "🏖️",
        }
        return f"<div style='font-size:50px'>{emoji_dict.get(query, '❓')}</div>"
    url = f"https://api.unsplash.com/search/photos?query={query}&client_id={UNSPLASH_ACCESS_KEY}&per_page=1"
    r = requests.get(url)
    if r.status_code == 200:
        data = r.json()
        if data["results"]:
            img_url = data["results"][0]["urls"]["small"]
            return f"<img src='{img_url}' width='100' style='border-radius:16px' />"
    return f"<div style='font-size:50px'>❓</div>"


def speak(word: str):
    """השמעת הגייה של המילה בעברית.

    אם gTTS מותקן, נשתמש בו להפקת קובץ MP3. אחרת נסתמך על ה-Web Speech API
    של הדפדפן כדי להקריא את המילה בצד הלקוח.
    """
    if GTTS_AVAILABLE:
        tts = gTTS(text=word, lang='he')
        fp = BytesIO()
        tts.write_to_fp(fp)
        st.audio(fp.getvalue(), format='audio/mp3')
    else:
        # שימוש ב-JavaScript להפעלת דיבור בדפדפן
        escaped = json.dumps(word)
        st.components.v1.html(
            f"<script>var u=new SpeechSynthesisUtterance({escaped});u.lang='he-IL';"
            "window.speechSynthesis.speak(u);</script>",
            height=0,
        )


def init_level_state():
    st.session_state.pair_attempts = {}
    st.session_state.matched = []
    st.session_state.hints = []


# נתונים לדוגמה עבור כל כיתה ורמות שונות
GRADE_LEVELS = {
    "כיתה א׳": [
        {"name": "חיות בסיסיות", "words": ["כלב", "חתול", "פרח", "בית"]},
        {"name": "חיות חווה", "words": ["פרה", "סוס", "כבשה", "תרנגולת"]},
    ],
    "כיתה ב׳": [
        {"name": "פירות", "words": ["תפוח", "בננה", "אשכולית", "ענבים"]},
        {"name": "ירקות", "words": ["עגבניה", "מלפפון", "גזר", "חסה"]},
    ],
    "כיתה ג׳": [
        {"name": "כלי תחבורה", "words": ["מכונית", "אופניים", "מטוס", "סירה"]},
        {"name": "תחבורה ציבורית", "words": ["אוטובוס", "רכבת", "מונית", "ספינה"]},
    ],
    "כיתה ד׳": [
        {"name": "מקומות בישראל", "words": ["ירושלים", "תל אביב", "חיפה", "ים המלח"]},
        {"name": "מקומות טבע", "words": ["כנרת", "גליל", "נגב", "חרמון"]},
    ],
    "כיתה ה׳": [
        {"name": "מושגים", "words": ["דמוקרטיה", "מדע", "היסטוריה", "תרבות"]},
        {"name": "מושגים נוספים", "words": ["כלכלה", "פילוסופיה", "טכנולוגיה", "אמנות"]},
    ],
    "כיתה ו׳": [
        {"name": "מושגים מתקדמים", "words": ["אחריות", "חדשנות", "סובלנות", "יצירתיות"]},
        {"name": "ערכים", "words": ["חקר", "שיתוף פעולה", "חשיבה ביקורתית", "יזמות"]},
    ],
}


st.title("משחק התאמה – תמונות ומילים בעברית")

# בחירת כיתה
selected_grade = st.sidebar.selectbox("בחר כיתה", list(GRADE_LEVELS.keys()))
if "grade" not in st.session_state or st.session_state.grade != selected_grade:
    st.session_state.grade = selected_grade
    st.session_state.level_idx = 0
    st.session_state.score = 0
    st.session_state.completed_levels = 0
    init_level_state()

levels = GRADE_LEVELS[st.session_state.grade]
level_idx = st.session_state.level_idx

# סיום כל הרמות
if level_idx >= len(levels):
    st.balloons()
    st.success(f"סיימת את כל הרמות ב{st.session_state.grade}! ניקוד סופי: {st.session_state.score}")
    share_msg = f"סיימתי את כל הרמות ב{st.session_state.grade} וקיבלתי {st.session_state.score} נקודות!"
    share_url = "https://wa.me/?text=" + urllib.parse.quote(share_msg)
    st.markdown(f"[שתף בוואטסאפ]({share_url})")
    st.stop()

current_level = levels[level_idx]
st.subheader(f"{st.session_state.grade} – {current_level['name']}")
st.write(f"שלב {level_idx+1} מתוך {len(levels)} | ניקוד: {st.session_state.score}")

# כפתור דילוג
if st.button("דלג לשלב הבא"):
    st.session_state.level_idx += 1
    init_level_state()
    st.experimental_rerun()

words = current_level["words"]
images_html = [fetch_image(w) for w in words]
words_shuffled = random.sample(words, len(words))

cols = st.columns(4)
for idx, word in enumerate(words):
    with cols[idx]:
        st.markdown(images_html[idx], unsafe_allow_html=True)
        if word not in st.session_state.matched:
            if st.button("בחר", key=f"img_{idx}"):
                st.session_state.selected_image = word
            if st.button("רמז", key=f"hint_{idx}") and word not in st.session_state.hints:
                st.session_state.hints.append(word)
                st.session_state.score = max(0, st.session_state.score - 3)
        else:
            st.markdown("✅")
        if word in st.session_state.hints:
            st.caption(word)

cols2 = st.columns(4)
for idx, word in enumerate(words_shuffled):
    with cols2[idx]:
        disabled = word in st.session_state.matched
        if st.button(word, key=f"word_{word}", disabled=disabled):
            st.session_state.selected_word = word
            speak(word)

# לוגיקת התאמה
if "selected_image" in st.session_state and "selected_word" in st.session_state:
    img = st.session_state.selected_image
    word = st.session_state.selected_word
    st.session_state.pair_attempts.setdefault(img, 0)
    st.session_state.pair_attempts[img] += 1
    if img == word:
        attempts = st.session_state.pair_attempts[img]
        points = 10 if attempts == 1 else 7 if attempts == 2 else 5
        st.session_state.score += points
        st.session_state.matched.append(img)
        st.success("התאמה נכונה!")
        speak("כל הכבוד")
    else:
        st.error("לא נכון, נסה שוב.")
        speak("נסה שוב")
    del st.session_state.selected_image
    del st.session_state.selected_word

# בדיקה אם השלב הושלם
if len(st.session_state.matched) == len(words):
    attempts_avg = sum(st.session_state.pair_attempts.values()) / len(words)
    if attempts_avg <= 1:
        stars = 3
    elif attempts_avg <= 2:
        stars = 2
    else:
        stars = 1
    st.session_state.completed_levels += 1
    st.markdown("### כל הכבוד! סיימת את השלב")
    st.markdown("⭐" * stars)
    share_msg = f"סיימתי את {current_level['name']} ב{st.session_state.grade} וקיבלתי {stars} כוכבים ו{st.session_state.score} נקודות!"
    share_url = "https://wa.me/?text=" + urllib.parse.quote(share_msg)
    st.markdown(f"[שתף בוואטסאפ]({share_url})")
    if st.button("המשך לשלב הבא"):
        st.session_state.level_idx += 1
        init_level_state()
        st.experimental_rerun()
    st.stop()
