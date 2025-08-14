import streamlit as st
import requests

UNSPLASH_ACCESS_KEY = st.secrets["UNSPLASH_KEY"] if "UNSPLASH_KEY" in st.secrets else None

def fetch_image(query):
    if not UNSPLASH_ACCESS_KEY:
        # ברירת מחדל אם אין מפתח – נחזיר אימוג'י
        emoji_dict = {
            "כלב": "🐕", "חתול": "🐱", "ארנב": "🐰", "צפרדע": "🐸",
            "אדום": "🔴", "כחול": "🔵", "צהוב": "🟡", "ירוק": "🟢"
        }
        return f"<div style='font-size:50px'>{emoji_dict.get(query, '❓')}</div>"
    url = f"https://api.unsplash.com/search/photos?query={query}&client_id={UNSPLASH_ACCESS_KEY}&per_page=1"
    r = requests.get(url)
    if r.status_code == 200:
        data = r.json()
        if data["results"]:
            img_url = data["results"][0]["urls"]["small"]
            return f"<img src='{img_url}' width='80' style='border-radius:16px' />"
    # לא מצא? נחזיר אימוג'י
    return f"<div style='font-size:50px'>❓</div>"

# דוגמה לנתונים דינמיים (מילים בלבד, תמונות נשלפות)
levels = [
    {"name": "חיות בסיסיות", "words": ["כלב", "חתול", "ארנב", "צפרדע"]},
    {"name": "צבעים", "words": ["אדום", "כחול", "צהוב", "ירוק"]}
]

st.title("משחק התאמות – תמונות אמתיות")

level_idx = st.number_input("איזה שלב?", min_value=0, max_value=len(levels)-1, value=0)
current_level = levels[level_idx]

st.markdown(f"### שלב: {current_level['name']}")

images_html = []
for word in current_level["words"]:
    images_html.append(fetch_image(word))

# מערבבים את המילים
import random
words_shuffled = random.sample(current_level["words"], len(current_level["words"]))

cols = st.columns(4)
for idx, html in enumerate(images_html):
    with cols[idx]:
        st.markdown(html, unsafe_allow_html=True)
        if st.button(f"בחר {idx+1}", key=f"img_{idx}"):
            st.session_state.selected_image = current_level["words"][idx]

cols2 = st.columns(4)
for idx, word in enumerate(words_shuffled):
    with cols2[idx]:
        if st.button(f"{word}", key=f"word_{idx}"):
            st.session_state.selected_word = word

if "selected_image" in st.session_state and "selected_word" in st.session_state:
    if st.session_state.selected_image == st.session_state.selected_word:
        st.success("התאמה נכונה!")
    else:
        st.error("לא נכון, נסה שוב.")
    del st.session_state.selected_image
    del st.session_state.selected_word
