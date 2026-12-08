import streamlit as st
from PIL import Image
import numpy as np
import cv2
import requests
import imagehash
from io import BytesIO
import os

# Mobile-friendly page config
st.set_page_config(
    page_title="Hot Hits Scanner",
    page_icon="🃏",
    layout="centered",
    initial_sidebar_state="collapsed"
)

# Custom CSS for clean mobile experience
st.markdown("""
<style>
    .block-container {
        padding-top: 1rem;
        padding-bottom: 1rem;
        max-width: 500px;
    }
    h1 {
        font-size: 1.8rem !important;
        text-align: center;
        margin-bottom: 0.5rem;
    }
    .stButton > button {
        width: 100%;
        height: 3rem;
        font-size: 1.1rem;
        border-radius: 12px;
    }
    .stCameraInput {
        margin-bottom: 1rem;
    }
    div[data-testid="stVerticalBlock"] > div {
        gap: 0.5rem;
    }
</style>
""", unsafe_allow_html=True)

st.title("🃏 Hot Hits Scanner")
st.caption("Japanese Pokémon & One Piece • Phone Camera")

# Game selection
game = st.radio(
    "Select Game",
    ["Pokémon (Japanese)", "One Piece (Japanese)"],
    horizontal=True,
    label_visibility="collapsed"
)

st.divider()

# Camera input
camera_photo = st.camera_input("Point camera at card and tap to capture", key="main_camera")

if camera_photo:
    image = Image.open(camera_photo)
    image_np = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)

    with st.spinner("Detecting card..."):
        # Simple card detection
        gray = cv2.cvtColor(image_np, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        edged = cv2.Canny(blurred, 40, 120)
        contours, _ = cv2.findContours(edged, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        contours = sorted(contours, key=cv2.contourArea, reverse=True)

        crop = None
        for contour in contours[:8]:
            peri = cv2.arcLength(contour, True)
            approx = cv2.approxPolyDP(contour, 0.02 * peri, True)
            if len(approx) == 4 and cv2.contourArea(contour) > 8000:
                pts = approx.reshape(4, 2).astype("float32")
                # Order points
                s = pts.sum(axis=1)
                diff = np.diff(pts, axis=1)
                rect = np.array([
                    pts[np.argmin(s)],
                    pts[np.argmin(diff)],
                    pts[np.argmax(s)],
                    pts[np.argmax(diff)]
                ], dtype="float32")
                # Perspective transform
                width = max(np.linalg.norm(rect[0]-rect[1]), np.linalg.norm(rect[2]-rect[3]))
                height = max(np.linalg.norm(rect[0]-rect[3]), np.linalg.norm(rect[1]-rect[2]))
                dst = np.array([[0,0],[width-1,0],[width-1,height-1],[0,height-1]], dtype="float32")
                M = cv2.getPerspectiveTransform(rect, dst)
                crop = cv2.warpPerspective(image_np, M, (int(width), int(height)))
                break

    col1, col2 = st.columns(2)
    with col1:
        st.image(image, caption="Original", use_container_width=True)
    with col2:
        if crop is not None:
            crop_pil = Image.fromarray(cv2.cvtColor(crop, cv2.COLOR_BGR2RGB))
            st.image(crop_pil, caption="Straightened Card", use_container_width=True)
            st.success("Card detected")
        else:
            st.warning("No clear card found. Try better lighting or flatter angle.")

    # Database lookup section
    st.subheader("Identify Card")
    if game == "Pokémon (Japanese)":
        search_term = st.text_input("Search Japanese Pokémon card name or number", placeholder="e.g. ピカチュウ or 025")
        if st.button("Search TCGdex", use_container_width=True) and search_term:
            try:
                # TCGdex Japanese search
                url = f"https://api.tcgdex.net/v2/ja/cards?name={search_term}"
                resp = requests.get(url, timeout=10)
                if resp.status_code == 200:
                    cards = resp.json()
                    if cards:
                        st.write(f"Found {len(cards)} results:")
                        for card in cards[:5]:
                            with st.expander(f"{card.get('name', 'Unknown')} ({card.get('id', '')})"):
                                if card.get("image"):
                                    img_url = card["image"] + "/high.webp"
                                    st.image(img_url, width=250)
                                st.write(f"**ID:** {card.get('id')}")
                                st.write(f"**Local ID:** {card.get('localId')}")
                    else:
                        st.info("No cards found. Try a different search.")
                else:
                    st.error("Could not reach TCGdex.")
            except Exception as e:
                st.error(f"Search error: {e}")
    else:
        # One Piece Japanese search via OPTCG API (open, no key required)
        search_term = st.text_input("Search One Piece card name or ID", placeholder="e.g. Luffy or OP01-001")
        if st.button("Search One Piece", use_container_width=True) and search_term:
            try:
                # Try direct card ID first if it looks like a card code
                if "-" in search_term and search_term.upper().startswith(("OP", "ST", "EB", "PRB")):
                    url = f"https://optcgapi.com/api/sets/card/{search_term.upper()}/"
                    resp = requests.get(url, timeout=10)
                    if resp.status_code == 200:
                        card = resp.json()
                        st.success("Card found")
                        if isinstance(card, dict):
                            st.write(f"**Name:** {card.get('card_name', card.get('name', 'Unknown'))}")
                            st.write(f"**Set:** {card.get('set_name', 'N/A')}")
                            st.write(f"**Rarity:** {card.get('rarity', 'N/A')}")
                            if card.get("card_image"):
                                st.image(card["card
