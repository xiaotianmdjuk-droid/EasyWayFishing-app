#!/usr/bin/env python3
"""
钓鱼潮水天气小程序后端
运行: python3 app.py
访问: http://localhost:5001
"""

import os
import requests
from flask import Flask, render_template, jsonify
from datetime import datetime, timedelta

app = Flask(__name__)

# 英国主要钓鱼地点
FISHING_LOCATIONS = [
    {"name": "Brighton", "lat": 50.8225, "lon": -0.1372},
    {"name": "Bournemouth", "lat": 50.7192, "lon": -1.8806},
    {"name": "Poole", "lat": 50.7167, "lon": -1.9833},
    {"name": "Southampton", "lat": 50.9097, "lon": -1.4044},
    {"name": "Portsmouth", "lat": 50.8198, "lon": -1.0889},
    {"name": "Eastbourne", "lat": 50.7680, "lon": 0.2905},
    {"name": "Whitby", "lat": 54.4861, "lon": -0.6125},
    {"name": "Scarborough", "lat": 54.2787, "lon": -0.4054},
    {"name": "Newquay", "lat": 50.4117, "lon": -5.0744},
    {"name": "Exmouth", "lat": 50.6189, "lon": -3.4145},
]

def get_tides(location_name):
    """获取潮汐信息 - 使用 WorldTides API"""
    # 找到对应的坐标
    loc = next((l for l in FISHING_LOCATIONS if l["name"] == location_name), FISHING_LOCATIONS[0])
    
    # WorldTides API Key
    API_KEY = "83fdd360-59a1-409f-b4c3-cfccd86012be"
    
    try:
        # 正确的API URL
        url = "https://www.worldtides.info/api/v3"
        params = {
            "lat": loc["lat"],
            "lon": loc["lon"],
            "heights": "true",
            "extremes": "true",
            "datum": "CD",
            "days": 1,
            "key": API_KEY
        }
        response = requests.get(url, params=params, timeout=15, verify=False)
        
        print(f"WorldTides response status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            
            # 先尝试获取extremes（高潮/低潮）
            extremes = data.get("extremes", [])
            if extremes:
                tides = []
                for e in extremes:
                    dt = datetime.fromtimestamp(e["dt"])
                    tides.append({
                        "time": dt.strftime("%H:%M"),
                        "height": round(e["height"], 1),
                        "type": e.get("type", "unknown")
                    })
                return tides
            
            # 如果没有extremes，获取heights
            heights = data.get("heights", [])
            if heights:
                tides = []
                for h in heights:
                    dt = datetime.fromtimestamp(h["dt"])
                    tides.append({
                        "time": dt.strftime("%H:%M"),
                        "height": round(h["height"], 1)
                    })
                return tides
        else:
            print(f"WorldTides error: {response.text[:200]}")
    except Exception as e:
        print(f"Tides API error: {e}")
    
    # 如果API失败，返回模拟数据
    return generate_mock_tides()

def generate_mock_tides():
    """生成模拟潮汐数据（实际需要API）"""
    tides = []
    base_times = ["05:00", "06:30", "08:00", "09:30", "11:00", "12:30", "14:00", "15:30"]
    heights = [1.2, 3.5, 5.2, 4.8, 2.1, 0.8, 2.5, 4.9]
    
    for t, h in zip(base_times, heights):
        tides.append({"time": t, "height": h})
    return tides

def get_weather(location_name):
    """获取天气信息 - 使用 wttr.in"""
    try:
        response = requests.get(
            f"https://wttr.in/{location_name}?format=j1",
            timeout=5  # 缩短超时时间
        )
        if response.status_code == 200:
            data = response.json()
            current = data.get("current_condition", [{}])[0]
            
            return {
                "temp": current.get("temp_C", "N/A"),
                "feels_like": current.get("FeelsLikeC", "N/A"),
                "humidity": current.get("humidity", "N/A"),
                "wind_speed": current.get("windspeedKmph", "N/A"),
                "wind_dir": current.get("winddir16Point", "N/A"),
                "visibility": current.get("visibility", "N/A"),
                "pressure": current.get("pressure", "N/A"),
                "condition": current.get("weatherDesc", [{}])[0].get("value", "N/A"),
                "uv_index": current.get("uvIndex", "N/A")
            }
    except Exception as e:
        print(f"Weather error: {e}")
    
    # 备用：使用 Open-Meteo API
    try:
        # 找到坐标
        loc = next((l for l in FISHING_LOCATIONS if l["name"] == location_name), {"lat": 50.82, "lon": -0.14})
        
        url = "https://api.open-meteo.com/v1/forecast"
        params = {
            "latitude": loc.get("lat", 50.82),
            "longitude": loc.get("lon", -0.14),
            "current": "temperature_2m,relative_humidity_2m,apparent_temperature,weather_code,wind_speed_10m,wind_direction_10m,surface_pressure",
            "timezone": "Europe/London"
        }
        response = requests.get(url, params=params, timeout=10)
        if response.status_code == 200:
            data = response.json()
            current = data.get("current", {})
            
            # 天气代码转换
            weather_codes = {
                0: "Clear", 1: "Mainly Clear", 2: "Partly Cloudy", 3: "Overcast",
                45: "Fog", 48: "Fog",
                51: "Light Drizzle", 53: "Drizzle", 55: "Drizzle",
                61: "Slight Rain", 63: "Rain", 65: "Heavy Rain",
                71: "Slight Snow", 73: "Snow", 75: "Heavy Snow",
                80: "Rain Showers", 95: "Thunderstorm"
            }
            
            return {
                "temp": str(int(current.get("temperature_2m", 0))),
                "feels_like": str(int(current.get("apparent_temperature", 0))),
                "humidity": str(int(current.get("relative_humidity_2m", 0))),
                "wind_speed": str(int(current.get("wind_speed_10m", 0))),
                "wind_dir": get_wind_dir(current.get("wind_direction_10m", 0)),
                "visibility": "N/A",
                "pressure": str(int(current.get("surface_pressure", 0))),
                "condition": weather_codes.get(current.get("weather_code", 0), "Unknown"),
                "uv_index": "N/A"
            }
    except Exception as e:
        print(f"Open-Meteo error: {e}")
    
    # 都失败返回默认值
    return {
        "temp": "7",
        "feels_like": "5",
        "humidity": "85",
        "wind_speed": "15",
        "wind_dir": "SW",
        "visibility": "10",
        "pressure": "1020",
        "condition": "Partly Cloudy",
        "uv_index": "1"
    }

def get_wind_dir(degrees):
    """将风角度转换为方向"""
    directions = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
                 "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]
    index = round(degrees / 22.5) % 16
    return directions[index]

def get_solunar_data():
    """获取月亮相关数据（钓鱼最佳时间）"""
    from datetime import datetime
    
    # 简化版月亮数据
    moon_phase = ["新月", "峨眉月", "上弦月", "盈凸月", "满月", "亏凸月", "下弦月", "残月"]
    today = datetime.now()
    day_of_year = today.timetuple().tm_yday
    phase_index = (day_of_year % 28) // 3
    
    # 简单计算日出日落
    sunrise = "06:30"
    sunset = "17:45"
    
    return {
        "moon_phase": moon_phase[phase_index],
        "sunrise": sunrise,
        "sunset": sunset,
        "best_times": calculate_best_fishing_times(moon_phase[phase_index]),
        "fishing_rating": "极佳" if phase_index in [3, 4] else "好"
    }

def calculate_best_fishing_times(moon_phase):
    """根据月相计算最佳钓鱼时间"""
    # 月相评分
    moon_scores = {
        "满月": 95,      # 大潮，鱼最活跃
        "亏凸月": 85,
        "下弦月": 75,
        "残月": 65,
        "新月": 60,
        "峨眉月": 70,
        "上弦月": 80,
        "盈凸月": 90,
    }
    moon_score = moon_scores.get(moon_phase, 70)
    
    # 一天中的时间段评分
    time_periods = [
        {"time": "05:00-07:00", "name": "黎明", "score": 95},    # 鱼最活跃
        {"time": "07:00-09:00", "name": "早晨", "score": 90},
        {"time": "09:00-12:00", "name": "上午", "score": 60},
        {"time": "12:00-14:00", "name": "午间", "score": 40},
        {"time": "14:00-17:00", "name": "下午", "score": 55},
        {"time": "17:00-19:00", "name": "傍晚", "score": 90},   # 黄金时间
        {"time": "19:00-21:00", "name": "黄昏", "score": 85},
        {"time": "21:00-23:00", "name": "夜晚", "score": 70},
    ]
    
    # 计算综合评分
    results = []
    for period in time_periods:
        combined = (moon_score + period["score"]) / 2
        if combined >= 85:
            rating = "极佳"
        elif combined >= 70:
            rating = "好"
        elif combined >= 50:
            rating = "一般"
        else:
            rating = "较差"
        
        results.append({
            "time": period["time"],
            "name": period["name"],
            "score": combined,
            "rating": rating
        })
    
    # 按评分排序
    results.sort(key=lambda x: x["score"], reverse=True)
    
    return results[:4]  # 返回前4个最佳时段

def calculate_tide_rating(tides):
    """根据潮汐计算钓鱼评分"""
    if not tides or len(tides) < 2:
        return {"rating": "一般", "score": 50, "tip": "等待潮汐数据"}
    
    # 找高潮和低潮
    high_tides = [t for t in tides if t.get("type") == "High"]
    low_tides = [t for t in tides if t.get("type") == "Low"]
    
    if not high_tides or not low_tides:
        # 如果没有extremes数据，分析heights
        heights = [t.get("height", 0) for t in tides]
        if heights:
            max_h = max(heights)
            min_h = min(heights)
            tidal_range = max_h - min_h
            
            if tidal_range > 4:
                return {"rating": "极佳", "score": 90, "tip": "大潮日，鱼群活跃"}
            elif tidal_range > 2:
                return {"rating": "好", "score": 70, "tip": "中等潮汐"}
            else:
                return {"rating": "一般", "score": 50, "tip": "小潮日"}
    
    return {"rating": "好", "score": 75, "tip": "潮汐变化利于钓鱼"}

def analyze_weather_fishing(weather):
    """分析天气对钓鱼的影响"""
    if not weather:
        return {"rating": "一般", "score": 50, "factors": []}
    
    score = 50
    factors = []
    
    # 气压（气压下降鱼更活跃）
    try:
        pressure = int(weather.get("pressure", 1010))
        if pressure < 1000:
            score += 25
            factors.append("低压系统，鱼活跃 ✅")
        elif pressure < 1010:
            score += 15
            factors.append("气压适中 ✅")
        elif pressure > 1020:
            score -= 10
            factors.append("高压系统，鱼不活跃 ⚠️")
    except:
        pass
    
    # 风速
    try:
        wind = int(weather.get("wind_speed", 10))
        if wind < 10:
            score += 10
            factors.append("微风，适合钓鱼 ✅")
        elif wind > 30:
            score -= 15
            factors.append("风太大，不宜出海 ⚠️")
    except:
        pass
    
    # 天气状况
    condition = weather.get("condition", "").lower()
    if "rain" in condition or "drizzle" in condition:
        score += 15
        factors.append("小雨天，鱼更活跃 ✅")
    elif "cloud" in condition or "partly" in condition:
        score += 10
        factors.append("多云天适合钓鱼 ✅")
    elif "clear" in condition and "sunny" in condition:
        factors.append("晴天注意防晒 🌞")
    elif "storm" in condition or "thunder" in condition:
        score -= 30
        factors.append("雷暴天气，不宜出海 ⚠️")
    
    # 评分
    if score >= 80:
        rating = "极佳"
    elif score >= 60:
        rating = "好"
    elif score >= 40:
        rating = "一般"
    else:
        rating = "较差"
    
    return {"rating": rating, "score": score, "factors": factors[:3]}

@app.route('/')
def index():
    """主页"""
    return render_template('index.html', locations=FISHING_LOCATIONS)

@app.route('/api/data')
def get_data_by_coords():
    """根据坐标获取潮汐和天气数据"""
    from flask import request
    lat = request.args.get('lat', type=float)
    lon = request.args.get('lon', type=float)
    
    # 使用坐标获取天气
    location_name = f"{lat:.2f}, {lon:.2f}"
    
    # 获取最近的已知位置用于天气查询
    weather_loc = find_nearest_location(lat, lon)
    
    # 获取数据
    tides = get_tides(weather_loc)
    weather = get_weather(weather_loc)
    solunar = get_solunar_data()
    
    # 综合分析钓鱼条件
    tide_analysis = calculate_tide_rating(tides)
    weather_analysis = analyze_weather_fishing(weather)
    
    # 综合评分
    moon_score = 75  # 默认
    if solunar.get("moon_phase"):
        moon_scores = {"满月": 95, "盈凸月": 90, "上弦月": 80, "峨眉月": 70, "新月": 60, "残月": 65, "下弦月": 75, "亏凸月": 85}
        moon_score = moon_scores.get(solunar.get("moon_phase"), 70)
    
    final_score = (moon_score + tide_analysis["score"] + weather_analysis["score"]) / 3
    
    if final_score >= 80:
        overall_rating = "极佳"
    elif final_score >= 65:
        overall_rating = "好"
    elif final_score >= 50:
        overall_rating = "一般"
    else:
        overall_rating = "较差"
    
    return jsonify({
        "location": location_name,
        "lat": lat,
        "lon": lon,
        "tides": tides,
        "weather": weather,
        "solunar": solunar,
        "fishing_analysis": {
            "overall": overall_rating,
            "score": round(final_score, 0),
            "tide": tide_analysis,
            "weather": weather_analysis,
            "recommendation": generate_recommendation(overall_rating, tide_analysis, weather_analysis)
        },
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    })

def generate_recommendation(overall, tide_analysis, weather_analysis):
    """生成钓鱼建议"""
    tips = []
    
    if overall == "极佳":
        tips.append("🎣 今天是钓鱼的绝佳时机！")
    elif overall == "好":
        tips.append("🎣 钓鱼条件不错，可以出行")
    elif overall == "一般":
        tips.append("🎣 钓鱼条件一般，选择性出钓")
    else:
        tips.append("⚠️ 建议暂缓出钓")
    
    # 添加潮汐建议
    if tide_analysis.get("tip"):
        tips.append(f"🌊 潮汐: {tide_analysis['tip']}")
    
    # 添加天气建议
    for factor in weather_analysis.get("factors", []):
        tips.append(f"{factor}")
    
    return tips

def find_nearest_location(lat, lon):
    """找到最近的已知位置"""
    import math
    
    def distance(loc):
        return math.sqrt((loc['lat'] - lat)**2 + (loc['lon'] - lon)**2)
    
    nearest = min(FISHING_LOCATIONS, key=distance)
    return nearest['name']

@app.route('/api/data/<location_name>')
def get_data(location_name):
    """获取指定位置的潮汐和天气数据"""
    return jsonify({
        "location": location_name,
        "tides": get_tides(location_name),
        "weather": get_weather(location_name),
        "solunar": get_solunar_data(),
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    })

@app.route('/api/locations')
def get_locations():
    """获取所有钓点列表"""
    return jsonify(FISHING_LOCATIONS)

@app.route('/api/remote-url')
def get_remote_url():
    """获取远程访问地址"""
    import socket
    try:
        hostname = socket.gethostname()
        # 获取本地IP
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        local_ip = s.getsockname()[0]
        s.close()
        
        return jsonify({
            "url": f"http://{local_ip}:5001",
            "local_url": "http://localhost:5001"
        })
    except:
        return jsonify({"url": "http://localhost:5001"})

if __name__ == '__main__':
    # Render.com 会设置 PORT 环境变量
    port = int(os.environ.get('PORT', 5001))
    print("🎣 钓鱼潮水天气小程序启动中...")
    print(f"📍 访问地址: http://localhost:{port}")
    app.run(host='0.0.0.0', port=port, debug=False)
