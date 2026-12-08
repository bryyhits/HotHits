import streamlit as st
from PIL import Image
import numpy as np
import cv2
import requests

st.set_page_config(page_title="Hot Hits Scanner", page_icon="🃏", layout="centered")

st.title("Hot Hits Scanner")
st.caption("Japanese Pokemon & One Piece")

game = st.radio("Game", ["Pokemon", "One Piece"], horizontal=True)

photo = st.camera_input("Take a photo of the card")

if photo:
    img = Image.open(photo)
    st.image(img, caption="Captured")

    search = st.text_input("Search card name or ID")
    if st.button("Search") and search:
        if game == "Pokemon":
            url = "https://api.tcgdex.net/v2/ja/cards?name=" + search
            r = requests.get(url)
            if r.status_code == 200:
                cards = r.json()
                for c in cards[:5]:
                    st.write(c.get("name"))
                    if c.get("image"):
                        st.image(c["image"] + "/high.webp")
        else:
            url = "https://optcgapi.com/api/sets/filtered/?card_name=" + search
            r = requests.get(url)
            if r.status_code == 200:
                for item in r.json()[:5]:
                    st.write(item.get("card_name"))
                    if item.get("card_image"):
                        st.image(item["card_image"])
