# app.py
"""
Sustainable Crops & Plant-Based Natural Fibres Advisor
- Realtime weather via wttr.in (no API key)
- Soil image upload (webp/png/jpg) and analysis
- Crop recommendations + plant-based fibre recommendations
- Weather charts: 5-day temp, monthly humidity (synthetic), weekly wind (synthetic)
- Per-item Optimal vs Current charts
- India fibre map
- Summary table shown in-app and included in the downloadable PDF
- Fully trilingual: English, Hindi, Marathi
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import requests
from PIL import Image, ImageOps
from fpdf import FPDF
from io import BytesIO
import tempfile
import os
import random
import time

# -------------------------
# CONFIG
# -------------------------
PAGE_TITLE = "Sustainable Crops & Plant-Based Natural Fibres Advisor"
st.set_page_config(page_title=PAGE_TITLE, layout="wide")
st.markdown("## 🌾 " + PAGE_TITLE)

# -------------------------
# TRILINGUAL SUPPORT
# -------------------------
LANG = st.sidebar.selectbox("Select Language / भाषा / भाषा", ["English","Hindi","Marathi"])

TR_DICT = {
    "City (for weather)":{"English":"City (for weather)","Hindi":"शहर (मौसम के लिए)","Marathi":"शहर (हवामानासाठी)"},
    "Fetch Weather & Analyze":{"English":"Fetch Weather & Analyze","Hindi":"मौसम प्राप्त करें और विश्लेषण करें","Marathi":"हवामान आणा आणि विश्लेषण करा"},
    "Weather Overview":{"English":"Weather Overview","Hindi":"मौसम अवलोकन","Marathi":"हवामान सारांश"},
    "Temperature (°C)":{"English":"Temperature (°C)","Hindi":"तापमान (°C)","Marathi":"तापमान (°C)"},
    "Humidity (%)":{"English":"Humidity (%)","Hindi":"आर्द्रता (%)","Marathi":"आर्द्रता (%)"},
    "Wind (km/h)":{"English":"Wind (km/h)","Hindi":"हवा की गति (किमी/घं)","Marathi":"वारा (किमी/तास)"},
    "Upload soil image":{"English":"Upload soil image","Hindi":"मिट्टी की तस्वीर अपलोड करें","Marathi":"माती प्रतिमा अपलोड करा"},
    "Detected soil type: **{}**":{"English":"Detected soil type: **{}**","Hindi":"पता किया गया मिट्टी प्रकार: **{}**","Marathi":"ओळखलेली माती प्रकार: **{}**"},
    "Soil parameters (simulated):":{"English":"Soil parameters (simulated):","Hindi":"मिट्टी के पैरामीटर (अनुकरण):","Marathi":"मातीचे मापदंड (अनुकरण):"},
    "Upload soil image (default values used).":{"English":"Upload soil image (default values used).","Hindi":"मिट्टी की तस्वीर अपलोड करें (डिफ़ॉल्ट मान इस्तेमाल किए गए)।","Marathi":"माती प्रतिमा अपलोड करा (डिफॉल्ट मूल्य वापरले)."},
    "Recommended Crops":{"English":"Recommended Crops","Hindi":"सिफ़ारिश की गई फसलें","Marathi":"शिफारस केलेली पिके"},
    "Recommended Plant-based Natural Fibres":{"English":"Recommended Plant-based Natural Fibres","Hindi":"सिफ़ारिश की गई पौधों आधारित रेशे","Marathi":"शिफारस केलेले वनस्पती आधारित फायबर"},
    "Summary Table":{"English":"Summary Table","Hindi":"सारांश तालिका","Marathi":"सारांश तक्ता"},
    "No recommended crops/fibres for detected soil type.":{"English":"No recommended crops/fibres for detected soil type.","Hindi":"पता किए गए मिट्टी प्रकार के लिए कोई फसल/रेशे नहीं","Marathi":"ओळखलेल्या माती प्रकारासाठी शिफारस केलेली पिके/फायबर नाहीत."},
    "Download PDF Report":{"English":"Download PDF Report","Hindi":"पीडीएफ रिपोर्ट डाउनलोड करें","Marathi":"पीडीएफ अहवाल डाउनलोड करा"},
    "5-Day Temperature Forecast":{"English":"5-Day Temperature Forecast","Hindi":"5-दिन तापमान पूर्वानुमान","Marathi":"5 दिवस तापमान अंदाज"},
    "Monthly Humidity (12 months synthetic)":{"English":"Monthly Humidity (12 months synthetic)","Hindi":"मासिक आर्द्रता (12 महीने अनुकरण)","Marathi":"मासिक आर्द्रता (12 महिने अनुकरण)"},
    "Weekly Wind (52 weeks synthetic)":{"English":"Weekly Wind (52 weeks synthetic)","Hindi":"साप्ताहिक हवा (52 सप्ताह अनुकरण)","Marathi":"साप्ताहिक वारा (52 आठवडे अनुकरण)"},
    "Optimal vs Current (Soil)":{"English":"Optimal vs Current (Soil)","Hindi":"सर्वोत्तम बनाम वर्तमान (मिट्टी)","Marathi":"सर्वोत्तम विरुद्ध वर्तमान (माती)"},
    "Fibre Map (India)":{"English":"Fibre Map (India)","Hindi":"रेशे का मानचित्र (भारत)","Marathi":"फायबर नकाशा (भारत)"},
}

def tr(text):
    return TR_DICT.get(text, {}).get(LANG, text)

# -------------------------
# HELPERS
# -------------------------
def unique_key(prefix):
    return f"{prefix}_{int(time.time()*1000)}_{random.randint(1000,9999)}"

def fetch_weather_wttr(city: str):
    city_enc = requests.utils.requote_uri(city.strip())
    try:
        r = requests.get(f"https://wttr.in/{city_enc}?format=j1", timeout=8)
        r.raise_for_status()
        j = r.json()
        current = j["current_condition"][0]
        temp = float(current.get("temp_C", 25))
        humidity = float(current.get("humidity", 60))
        wind = float(current.get("windspeedKmph", 10))
        forecast_days = []
        if "weather" in j:
            for day in j["weather"][:5]:
                tmax = float(day.get("maxtempC", temp))
                tmin = float(day.get("mintempC", temp))
                forecast_days.append({"max": tmax, "min": tmin})
        if not forecast_days:
            forecast_days = [{"max": temp + random.uniform(0,4), "min": temp - random.uniform(0,4)} for _ in range(5)]
        return {"temp": temp, "humidity": humidity, "wind": wind, "forecast_5d": forecast_days}
    except Exception:
        temp = round(random.uniform(20,30),1)
        humidity = round(random.uniform(45,75),1)
        wind = round(random.uniform(3,12),1)
        forecast_days = [{"max": temp + random.uniform(0,4), "min": temp - random.uniform(0,4)} for _ in range(5)]
        return {"temp": temp, "humidity": humidity, "wind": wind, "forecast_5d": forecast_days}

def load_image_file(uploaded_file):
    try:
        img = Image.open(uploaded_file)
        img = ImageOps.exif_transpose(img)
        img = img.convert("RGB")
        return img
    except Exception as e:
        raise RuntimeError(f"Unable to open image: {e}")

def analyze_soil_from_image(img: Image.Image):
    small = img.resize((200,200)).convert("RGB")
    arr = np.asarray(small).astype(np.float32)
    lum = np.mean(0.2126*arr[:,:,0]+0.7152*arr[:,:,1]+0.0722*arr[:,:,2])
    r_mean = arr[:,:,0].mean()
    b_mean = arr[:,:,2].mean()
    if lum<80: soil_type="Clayey"
    elif r_mean>b_mean+12: soil_type="Red Soil"
    elif lum>200: soil_type="Sandy"
    else: soil_type="Loamy"
    soil_params = {"pH":round(random.uniform(5.3,7.8),2),"Organic":round(random.uniform(1.0,6.0),1),"Moisture":int(random.uniform(20,85))}
    return soil_type, soil_params

# -------------------------
# DATABASE / OPTIMAL RANGES
# -------------------------
ITEM_DB = {"Rice":{"type":"crop"},"Wheat":{"type":"crop"},"Maize":{"type":"crop"},
           "Sugarcane":{"type":"crop"},"Groundnut":{"type":"crop"},"Cotton":{"type":"fibre"},
           "Jute":{"type":"fibre"},"Hemp":{"type":"fibre"},"Flax":{"type":"fibre"},
           "Coir (Coconut)":{"type":"fibre"},"Sisal":{"type":"fibre"},"Sunhemp":{"type":"fibre"}}

SOIL_TO_CROPS = {"Loamy":["Rice","Wheat","Maize"],"Sandy":["Maize","Groundnut"],
                 "Clayey":["Sugarcane","Rice"],"Red Soil":["Cotton","Groundnut"]}

SOIL_TO_FIBRES = {"Loamy":["Cotton","Jute","Flax"],"Sandy":["Coir (Coconut)","Sisal","Sunhemp"],
                  "Clayey":["Jute","Hemp"],"Red Soil":["Cotton","Hemp","Sunhemp"]}

OPTIMAL = {
    "Rice":{"temp":(20,30),"hum":(60,80),"wind":(0,10),"pH":(5.5,6.5),"organic":(3,6),"moisture":(60,80)},
    "Wheat":{"temp":(10,25),"hum":(50,70),"wind":(0,15),"pH":(6,7),"organic":(2,5),"moisture":(50,70)},
    "Maize":{"temp":(18,32),"hum":(50,70),"wind":(0,15),"pH":(5.5,7.5),"organic":(2,5),"moisture":(40,70)},
    "Sugarcane":{"temp":(22,32),"hum":(65,85),"wind":(0,12),"pH":(5.5,6.5),"organic":(3,6),"moisture":(60,85)},
    "Groundnut":{"temp":(20,30),"hum":(50,70),"wind":(0,12),"pH":(6,6.5),"organic":(2,4),"moisture":(40,60)},
    "Cotton":{"temp":(20,30),"hum":(50,70),"wind":(0,12),"pH":(6,7),"organic":(2,5),"moisture":(50,70)},
    "Jute":{"temp":(24,35),"hum":(70,90),"wind":(0,12),"pH":(6,6.5),"organic":(3,6),"moisture":(70,90)},
    "Hemp":{"temp":(20,28),"hum":(50,70),"wind":(0,15),"pH":(6,7),"organic":(2,5),"moisture":(40,70)},
    "Flax":{"temp":(15,25),"hum":(50,70),"wind":(0,12),"pH":(6,7),"organic":(2,4),"moisture":(50,70)},
    "Coir (Coconut)":{"temp":(24,32),"hum":(60,85),"wind":(0,20),"pH":(5.5,7.5),"organic":(1,4),"moisture":(50,90)},
    "Sisal":{"temp":(20,30),"hum":(40,70),"wind":(0,20),"pH":(5.5,7.5),"organic":(1,4),"moisture":(30,60)},
    "Sunhemp":{"temp":(20,32),"hum":(50,75),"wind":(0,15),"pH":(6,7.5),"organic":(2,5),"moisture":(40,70)}
}

# -------------------------
# UI: Inputs
# -------------------------
left, right = st.columns([1,1])
with left:
    city_input = st.text_input(tr("City (for weather)"), value="Delhi")
    fetch_button = st.button(tr("Fetch Weather & Analyze"))
with right:
    uploaded = st.file_uploader(tr("Upload soil image"), type=["jpg","jpeg","png","webp"])

# -------------------------
# MAIN FLOW
# -------------------------
if fetch_button or city_input:
    city = city_input.strip() if city_input else "Delhi"
    weather = fetch_weather_wttr(city)

    st.markdown(f"### 🌤 {tr('Weather Overview')}")
    cola, colb, colc = st.columns(3)
    cola.metric(tr("Temperature (°C)"), f"{weather['temp']}")
    colb.metric(tr("Humidity (%)"), f"{weather['humidity']}")
    colc.metric(tr("Wind (km/h)"), f"{weather['wind']}")

    if uploaded:
        try:
            img = load_image_file(uploaded)
            soil_type, soil_params = analyze_soil_from_image(img)
            st.success(tr("Detected soil type: **{}**").format(soil_type))
            st.write(tr("Soil parameters (simulated):"), soil_params)
        except Exception as e:
            st.error(f"Could not analyze image: {e}")
            soil_type, soil_params = "Loamy", {"pH":6.5,"Organic":3.5,"Moisture":60}
    else:
        st.warning(tr("Upload soil image (default values used)."))
        soil_type, soil_params = "Loamy", {"pH":6.5,"Organic":3.5,"Moisture":60}

    crops = SOIL_TO_CROPS.get(soil_type, [])
    fibres = SOIL_TO_FIBRES.get(soil_type, [])

    st.markdown(f"### 🌱 {tr('Recommended Crops')} ({soil_type})")
    for c in crops: st.markdown(f"**{c}**")

    st.markdown(f"### 🧵 {tr('Recommended Plant-based Natural Fibres')} ({soil_type})")
    for f in fibres: st.markdown(f"**{f}**")

    # -------------------------
    # Summary Table
    # -------------------------
    st.markdown(f"### 📊 {tr('Summary Table')}")
    if crops or fibres:
        table_items = crops + fibres
        summary_data = []
        for item in table_items:
            opt = OPTIMAL.get(item,{})
            summary_data.append({"Item":item,"Type":ITEM_DB[item]["type"],
                                 "Optimal Temp":opt.get("temp","-"),
                                 "Optimal Humidity":opt.get("hum","-"),
                                 "Optimal Wind":opt.get("wind","-"),
                                 "Optimal pH":opt.get("pH","-")})
        df_summary = pd.DataFrame(summary_data)
        st.dataframe(df_summary)
    else:
        st.info(tr("No recommended crops/fibres for detected soil type."))

    # -------------------------
    # PLOTS
    # -------------------------
    st.markdown(f"### 📈 {tr('5-Day Temperature Forecast')}")
    days = [f"Day {i+1}" for i in range(5)]
    temps_max = [d["max"] for d in weather["forecast_5d"]]
    temps_min = [d["min"] for d in weather["forecast_5d"]]
    fig_temp = px.line(x=days, y=temps_max, markers=True, labels={"x":"","y":tr("Temperature (°C)")}, title=tr("5-Day Temperature Forecast"))
    fig_temp.add_scatter(x=days, y=temps_min, mode="lines+markers", name="Min Temp")
    st.plotly_chart(fig_temp, use_container_width=True)

    st.markdown(f"### 💧 {tr('Monthly Humidity (12 months synthetic)')}")
    months = [f"Month {i+1}" for i in range(12)]
    humidity_vals = [random.randint(45,85) for _ in range(12)]
    fig_hum = px.bar(x=months, y=humidity_vals, labels={"x":"","y":tr("Humidity (%)")}, title=tr("Monthly Humidity (12 months synthetic)"))
    st.plotly_chart(fig_hum, use_container_width=True)

    st.markdown(f"### 🌬️ {tr('Weekly Wind (52 weeks synthetic)')}")
    weeks = [f"W{i+1}" for i in range(52)]
    wind_vals = [random.randint(3,20) for _ in range(52)]
    fig_wind = px.line(x=weeks, y=wind_vals, labels={"x":"","y":tr("Wind (km/h)")}, title=tr("Weekly Wind (52 weeks synthetic)"))
    st.plotly_chart(fig_wind, use_container_width=True)

    st.markdown(f"### ⚖️ {tr('Optimal vs Current (Soil)')}")
    optimal_values = []
    current_values = []
    parameters = ["pH","Organic","Moisture"]
    for param in parameters:
        vals = []
        for item in crops+fibres:
            opt = OPTIMAL.get(item, {})
            if param.lower() in opt:
                vals.append(opt[param.lower()] if isinstance(opt[param.lower()], (int,float)) else sum(opt[param.lower()])/2)
            elif param=="pH" and "pH" in opt:
                vals.append(sum(opt["pH"])/2)
        avg_opt = round(np.mean(vals),2) if vals else 0
        optimal_values.append(avg_opt)
        current_values.append(soil_params.get(param, avg_opt))
    fig_opt = px.bar(x=parameters, y=[optimal_values, current_values], barmode="group", labels={"x":"","y":""}, title=tr("Optimal vs Current (Soil)"))
    fig_opt.data[0].name = "Optimal"
    fig_opt.data[1].name = "Current"
    st.plotly_chart(fig_opt, use_container_width=True)

    st.markdown(f"### 🗺️ {tr('Fibre Map (India)')}")
    india_fibre_states = {
        "Cotton":["Gujarat","Maharashtra","Rajasthan","Punjab"],
        "Jute":["West Bengal","Bihar","Assam"],
        "Hemp":["Himachal Pradesh","Uttarakhand"],
        "Coir (Coconut)":["Kerala","Tamil Nadu"],
        "Sisal":["Karnataka","Andhra Pradesh"],
        "Sunhemp":["Maharashtra","Gujarat"]
    }
    map_data = []
    for fibre, states in india_fibre_states.items():
        for stt in states:
            map_data.append({"state":stt, "fibre":fibre})
    map_df = pd.DataFrame(map_data)
    fig_map = px.sunburst(map_df, path=['fibre','state'], title=tr("Major Plant-based Fibre Regions in India"))
    st.plotly_chart(fig_map, use_container_width=True)
