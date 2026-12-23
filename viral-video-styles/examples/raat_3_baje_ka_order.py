# "Raat 3 baje ka order": a delivery boy, an empty mansion and one roti.
film = Film(look="horror", title="Raat 3 baje ka order", kicker="Ek delivery boy ki kahani", music="dread", title_scenes=1, title_color="red")
MOON = dict(c=(150, 180, 255), flicker=0)

# 1
s = film.scene("street", time="night", say="Raat ke 3 baje, ek *order aaya.*", voice="रात के तीन बजे... एक order आया।", seconds=3.6, signs=("CHAI", "KIRANA", "MITHAI"))
s.dark(.46, fog=.7).lamp(.74, .30, r=.40, k=1.2, flicker=.35)
s.add("scooter", x=.30, y=.70, size=.24, c="slate", box_c="tomato", text="FOOD", z=.7)
b = s.add("delivery", x=.62, size=.36, mood="tired")
b.do("phone")
p = s.add("phone", size=.085, text="3:00", screen="lemon")
b.hold(p)
b.feel("shocked", at="@order")
s.lamp(.68, .53, r=.12, k=.9, c=(255, 240, 170), flicker=0, at="@order")
s.sfx("ding", at="@order")

# 2
s = film.scene("plain", color="ink", say="Sirf ek roti. Address... *Purani Haveli.*", voice="सिर्फ़ एक रोटी। Address... पुरानी हवेली।", seconds=3.8)
s.dark(.30, fog=.3).lamp(.5, .40, r=.55, k=1.05, c=(255, 226, 180), flicker=.12)
c = s.card("NEW ORDER", ["1 x Roti", "3:00 AM", "*Purani Haveli"], "ACCEPT", icon="plate", x=.5, y=.40, size=.52)
c.pop(.05).squash(at=3.1)
s.sfx("heartbeat", at=.6)

# 3
s = film.scene("haveli", time="night", say="Andar koi light nahi. *Maine khatkhataya.*", voice="अंदर कोई light नहीं। मैंने खटखटाया।", seconds=4.2)
s.dark(.56, fog=.8).lamp(.80, .12, r=.80, k=.8, **MOON)
b = s.add("delivery", x=.28, size=.27, mood="scared").do("point", at="@maine", by=1.6)
s.lamp(on=b, dx=.12, dy=-.17, r=.26, k=1.0, c=(255, 236, 190), flicker=.06)
s.camera(zoom=1.0, at=0, by=0).camera(zoom=1.28, x=.46, y=.58, at=1.2, by=2.4)
s.sfx("wind", at=0).sfx("knock", at="@khatkhataya")

# 4
s = film.scene("haveli", time="night", say="Darwaza... *khud khul gaya.*", voice="दरवाज़ा... खुद खुल गया।", seconds=3.0, door=1, enter="cut")
s.dark(.52, fog=.8).lamp(.80, .12, r=.80, k=.7, **MOON)
b = s.add("delivery", x=.25, size=.27, mood="shocked")
s.lamp(on=b, dx=.12, dy=-.17, r=.24, k=1.0, c=(255, 236, 190), flicker=.06)
s.eyes(.5, .545, at=2.2, size=.006, gap=.045)
s.camera(zoom=1.28, x=.46, y=.58, at=0, by=0).camera(zoom=1.5, x=.50, y=.56, at=.6, by=2.2)
s.sfx("creak", at=0)

# 5
s = film.scene("corridor", say="Andar ek *dadi* khadi thi.", voice="अंदर एक दादी खड़ी थी।", seconds=3.4)
s.dark(.20, fog=.6).lamp(.5, .20, r=.46, k=1.2, flicker=.55)
d = s.add("dadi", x=.5, y=.452, size=.165, mood="neutral")
s.camera(zoom=1.0, at=0, by=0).camera(zoom=1.35, x=.5, y=.40, at=.2, by=3.0)
s.sfx("drip", at=.4).sfx("whisper", at=1.6)

# 6
s = film.scene("corridor", say="Boli... beta, *bahut bhookh lagi hai.*", voice="बोली... बेटा, बहुत भूख लगी है।", seconds=3.8, enter="cut")
s.dark(.16, fog=.5).lamp(.5, .16, r=.52, k=1.25, flicker=.4)
d = s.add("dadi", x=.5, y=.92, size=.72, mood="sly")
d.do("open", at="@beta").says("Beta, roti laaye ho?", at="@beta", by=2.4, side="up")

# 7
s = film.scene("plain", color="ink", say="Tabhi app par dikha... customer *3 saal pehle mar chuki hai.*", voice="तभी app पर दिखा... ये customer तीन साल पहले मर चुकी है।", seconds=4.6)
s.dark(.28, fog=.3).lamp(.5, .38, r=.50, k=1.1, c=(255, 120, 110), flicker=.2)
c = s.card("ORDER CANCELLED", ["Customer: Kamla Devi", "*Died in 2023"], "GO BACK", x=.5, y=.38, size=.44, accent="red")
c.pop(.05).shake(at="@3", by=1.2)
s.sfx("wrong", at=.05).sfx("heartbeat", at=.7)

# 8
s = film.scene("corridor", say="Toh phir... *ye kaun hai?*", voice="तो फिर... ये कौन है?", seconds=3.2)
s.dark(.13, fog=.5).lamp(.5, .20, r=.34, k=1.0, flicker=.8, until="@ye").lamp(.5, .40, r=.52, k=1.25, c=(255, 70, 50), flicker=.4, at="@ye")
g = s.add("ghost", x=.5, y=.452, size=.165).hide("@ye")
g2 = s.add("ghost", x=.5, y=1.16, size=1.10, mood="shocked").show("@ye")
s.glow(g2, at="@ye", size=1.1).shake(at="@ye", by=.7, k=2.2, sound=None)
s.sfx("riser", at=.0).sfx("sting", at="@ye", k=1.2)

# 9
s = film.scene("forest", time="night", say="Main *bhaaga!*", voice="मैं भागा!", seconds=2.2, enter="cut")
s.dark(.46, fog=1.0).lamp(.72, .22, r=.60, k=.9, **MOON)
b = s.add("delivery", x=-.05, size=.34, mood="scared").do("run").move(x=.78, at=0, by=2.1, ease="linear")
s.eyes(.10, .46, at=.7, size=.009, gap=.07)
s.sfx("heartbeat", at=0)

# 10
s = film.scene("bedroom", time="night", say="Ghar pahuncha. Phone baja. *Rating aayi thi.*", voice="घर पहुँचा। phone बजा। Rating आई थी।", seconds=4.2)
s.dark(.34, fog=.25).lamp(.74, .50, r=.40, k=1.05, flicker=.08)
b = s.add("delivery", x=.66, size=.42, mood="scared", hair="short")
b.do("phone")
p = s.add("phone", size=.10, text="5/5", screen="lemon")
b.hold(p)
s.sfx("ding", at="@phone")

# 11
s = film.scene("plain", color="ink", say='"Roti thandi thi. *Kal phir aana.*"', voice="रोटी ठंडी थी... कल फिर आना।", seconds=4.4)
s.dark(.24, fog=.5).lamp(.5, .32, r=.46, k=1.05, c=(255, 226, 180), flicker=.15, until="@kal")
c = s.card("RATING: 5 / 5", ["Kamla Devi", "Roti thandi thi.", "*Kal phir aana."], None, x=.5, y=.36, size=.40, accent="red")
c.pop(.05)
s.eyes(.5, .60, at="@kal", size=.020, gap=.20)
s.sfx("whisper", at="@kal").sfx("bell", at="@kal")
