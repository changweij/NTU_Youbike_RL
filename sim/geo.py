"""經緯度和模擬器座標（公尺）之間的換算。

模擬器的 x 往東、y 往北，原點是下面的 LAT0、LON0。範圍只有幾公里，用等距圓柱投影，誤差遠小於 1 公尺。
"""
import math

LAT0, LON0 = 25.0175, 121.5375
_MX = 111320.0 * math.cos(math.radians(LAT0))
_MY = 110574.0


def to_xy(lat, lon):
    return ((lon - LON0) * _MX, (lat - LAT0) * _MY)


def to_latlon(x, y):
    return (LAT0 + y / _MY, LON0 + x / _MX)
