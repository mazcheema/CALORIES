"""Run with streamlit run app.py"""
import json
import os
from datetime import datetime, timedelta
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

import streamlit as st

st.set_page_config(page_title="Rozana | Food diary", page_icon="🥣")
today = datetime.now(ZoneInfo("Asia/Karachi")).date()
meals = ["Breakfast", "Lunch", "Dinner", "Snacks"]
factors = {"Sedentary": 1.2, "Lightly active": 1.375, "Moderately active": 1.55,
           "Very active": 1.725, "Extra active": 1.9}
goals = {"Maintain": 0, "Gradual loss": -250, "Gradual gain": 250}

# Approximate household servings: name | portion | grams kcal protein carbs fat
TABLE = """Roti|1 medium, plain|40 110 4 22 1
Paratha|1 medium|80 260 5 36 11
Naan|1 medium|100 290 9 53 5
Chawal|1 cup cooked|158 205 4.3 45 0.4
Chicken biryani|1 cup|220 380 18 48 13
Chicken pulao|1 cup|210 340 16 46 10
Khichdi|1 bowl|200 240 8 43 4
Daal masoor|1 bowl cooked|180 210 13 31 4
Daal moong|1 bowl cooked|180 190 11 28 4
Chana daal|1 bowl cooked|180 240 12 35 6
Cholay|1 bowl|170 270 12 38 8
Rajma|1 bowl|180 225 13 34 4
Chicken salan|1 bowl, boneless|180 280 25 9 16
Chicken karahi|1 bowl, boneless|180 335 30 9 20
Chicken tikka|1 boneless piece|100 180 27 2 7
Chicken breast|1 cooked fillet|120 198 37 0 4.3
Beef keema|1 small bowl|150 310 25 8 20
Seekh kebab|1 beef kebab|75 170 15 3 11
Haleem|1 bowl|200 300 18 30 12
Nihari|1 bowl|200 360 23 13 24
Fish grilled|1 fillet|120 180 27 0 8
Aloo gobi|1 cup|160 160 4 23 6
Bhindi|1 cup cooked|150 145 3 15 8
Palak|1 cup cooked with oil|160 120 5 9 7
Mixed sabzi|1 cup|160 155 4 21 6
Kachumber|1 cup|120 35 1 7 0.3
Dahi|1 cup plain|245 150 8.5 11.5 8
Raita|1 small bowl|125 80 4 7 4
Milk|1 glass whole|250 153 8 12 8
Chai|1 cup, 60 g milk + 1 tsp sugar|180 53 2 7 2
Lassi|1 glass sweet|250 190 7 27 6
Egg boiled|1 large|50 78 6.3 0.6 5.3
Omelette|2 eggs + 1 tsp oil|110 190 13 1 15
Bread|1 slice|28 75 3 14 1
Oats|half cup dry|40 152 5 27 3
Banana|1 medium peeled|118 105 1.3 27 0.4
Apple|1 medium|182 95 0.5 25 0.3
Mango|1 cup diced|165 99 1.4 25 0.6
Guava|1 medium|100 68 2.6 14 1
Orange|1 medium peeled|131 62 1.2 15 0.2
Dates|3 small|21 60 0.5 16 0.1
Almonds|10 nuts|12 70 2.5 2.6 6
Peanuts|1 handful|28 166 7 6 14
Samosa|1 potato|90 240 5 29 12
Pakora|3 small|75 210 6 21 11
Kheer|1 small bowl|150 210 6 33 6
Gulab jamun|1 piece|50 160 3 25 5
Ghee|1 tsp|5 45 0 0 5
Cooking oil|1 tsp|5 45 0 0 5
Sugar|1 tsp|4 16 0 4 0"""
foods = {}
for line in TABLE.splitlines():
    name, portion, values = line.split("|")
    foods[name] = [portion, *map(float, values.split())]

# The browser owns the diary. Only send changes back to Python on first load.
storage = st.components.v2.component("rozana_store", js="""
export default function({data, setStateValue}) {
  const key = "rozana.diary.v1";
  try {
    if (data === "load") {
      setStateValue("saved", localStorage.getItem(key) || "{}");
    } else {
      localStorage.setItem(key, data);
    }
  } catch (error) { setStateValue("failed", true); }
}
""")
state = st.session_state
result = storage(key="diary", data=json.dumps(state.db) if "db" in state else "load",
                 on_saved_change=lambda: None, on_failed_change=lambda: None)
if result.failed:
    st.error("Browser storage is unavailable. Allow site data and reload.")
    st.stop()
if "db" not in state:
    if not result.saved:
        st.info("Opening your diary…")
        st.stop()
    state.db = json.loads(result.saved)
    st.rerun()
db = state.db
log = db.setdefault("log", {})
custom = db.setdefault("foods", {})
foods.update(custom)
CATEGORIES = {
    "Bread & grains": ['Roti', 'Paratha', 'Naan', 'Chawal', 'Bread', 'Oats'],
    "Rice dishes": ['Chicken biryani', 'Chicken pulao', 'Khichdi'],
    "Daal & beans": ['Daal masoor', 'Daal moong', 'Chana daal', 'Cholay', 'Rajma'],
    "Meat & fish": ['Chicken salan', 'Chicken karahi', 'Chicken tikka', 'Chicken breast', 'Beef keema', 'Seekh kebab', 'Haleem', 'Nihari', 'Fish grilled'],
    "Vegetables": ['Aloo gobi', 'Bhindi', 'Palak', 'Mixed sabzi', 'Kachumber'],
    "Dairy & drinks": ['Dahi', 'Raita', 'Milk', 'Chai', 'Lassi'],
    "Eggs": ['Egg boiled', 'Omelette'],
    "Fruit & nuts": ['Banana', 'Apple', 'Mango', 'Guava', 'Orange', 'Dates', 'Almonds', 'Peanuts'],
    "Snacks & sweets": ['Samosa', 'Pakora', 'Kheer', 'Gulab jamun'],
    "Oil & sugar": ['Ghee', 'Cooking oil', 'Sugar'],
}

if custom:
    CATEGORIES["My foods"] = list(custom)
recent = list(dict.fromkeys(row[1] for date_key in sorted(log, reverse=True)
                            for row in reversed(log[date_key])))[:10]
if recent:
    CATEGORIES["Recently logged"] = recent



def calculate(p):
    if not p or p.get("paused") or p["age"] < 18 or p["status"] != "Neither":
        return None
    w, h, a = p["kg"], p["cm"], p["age"]
    if p.get("sex") not in ("Male", "Female"):
        return None
    offset = 5 if p["sex"] == "Male" else -161
    rest = 10*w + 6.25*h - 5*a + offset
    factor = factors[p["activity"]]
    change = goals[p["goal"]]
    if change < 0 and w / (h/100)**2 < 18.5:
        return None
    raw = rest * factor + change
    if raw < 1800:
        return None
    return round(raw), (f"Resting energy = 10 × {w} + 6.25 × {h:g} − 5 × {a} "
                        f"{offset:+} = {rest:.2f} kcal/day\n\n"
                        f"Maintenance = {rest:.2f} × {factor} = {rest*factor:.2f} kcal/day"
                        f"\n\nGoal adjustment = {change:+} kcal/day → {round(raw)} kcal/day")


def profile():
    if state.pop("profile_saved", False):
        st.success("Profile saved.")
    p = db.get("profile", {})
    genders = ["Male", "Female", "Nonbinary", "Self-describe", "Prefer not to say"]
    gender = st.radio("Gender", genders, genders.index(p.get("gender", "Prefer not to say")),
                      horizontal=True)
    description = ""
    if gender == "Self-describe":
        description = st.text_input("Your gender (optional)", p.get("description", ""), max_chars=60)
    age = st.number_input("Age in years", 0, 120, p.get("age"), placeholder="Enter age")
    options = ["Neither", "Pregnant", "Breastfeeding", "Unsure"]
    status = st.selectbox("Pregnancy or breastfeeding", options,
                          index=options.index(p["status"]) if p else None,
                          placeholder="Choose an option",
                          format_func=lambda x: "Neither / not applicable" if x == "Neither" else x)
    formulas = ["Male", "Female", "Track food without a target"]
    default = p.get("sex") if gender == p.get("gender") else gender
    sex = st.radio("Mifflin–St Jeor formula", formulas,
                   formulas.index(default) if default in formulas else 2,
                   key="formula_" + gender, horizontal=True)
    st.caption("The equation has two versions. Choose either independently of gender, "
               "or track meals without a target. A dietitian can help if you're unsure.")
    if age is None or age < 18 or status != "Neither":
        if p and not p.get("paused"):
            p["paused"] = True
            st.rerun()
        if age is None or status is None:
            st.info("Enter your age and choose a status to continue.")
        else:
            st.info("Targets are unavailable for this profile. Please consult a registered dietitian.")
        return
    kg = st.number_input("Weight (kg)", 20., 400., p.get("kg", 70.), .1)
    height = p.get("cm", 170.)
    if st.radio("Height unit", ["cm", "ft / in"], horizontal=True) == "cm":
        cm = st.number_input("Height (cm)", 90., 250., float(height), .1)
    else:
        inches = round(height / 2.54, 2)
        feet = st.number_input("Feet", 2, 8, int(inches//12))
        inch = st.number_input("Inches", 0., 11.99, round(inches%12, 2), .1)
        cm = round((12*feet+inch)*2.54, 4)
        st.caption(f"{cm:g} cm")
        if not 90 <= cm <= 250:
            st.warning("Check your height.")
            return
    activity = st.selectbox("Activity", list(factors), list(factors).index(p.get("activity","Sedentary")),
                            format_func=lambda x: f"{x} · × {factors[x]}")
    goal = st.radio("Goal", list(goals), list(goals).index(p.get("goal","Maintain")), horizontal=True)
    draft = dict(gender=gender, description=description, age=age, status=status, sex=sex, kg=kg, cm=cm, activity=activity, goal=goal)
    target = calculate(draft)
    if target:
        st.write(target[1])
    elif sex == formulas[2]:
        st.info("Food logging and nutrient totals will remain available.")
    else:
        st.info("This estimate falls below the app’s 1,800 kcal cutoff or requests loss at low BMI. "
                "Please consult a registered dietitian.")
    if st.button("Save profile", type="primary", width="stretch"):
        db["profile"] = draft
        state.profile_saved = True
        st.rerun()


def totals(day):
    return [sum(row[2]*foods[row[1]][i] for row in log.get(str(day), [])) for i in range(2,6)]


def dashboard(day):
    target = calculate(db.get("profile"))
    kcal, protein, carbs, fat = totals(day)
    a, b, c = st.columns(3)
    a.metric("Eaten", f"{kcal:,.0f} kcal")
    b.metric("Daily target", target[0] if target else "—")
    diff = target[0]-kcal if target else 0
    c.metric("Remaining" if diff >= 0 else "Above estimate", f"{abs(diff):,.0f}" if target else "—")
    if target:
        st.progress(min(kcal/target[0], 1.0))
        with st.expander("How your current target is calculated"):
            st.write(target[1])
    else:
        st.caption("No target. Check Profile or consult a registered dietitian.")
    st.write(f"**Protein** {protein:.1f} g　 ·　 **Carbs** {carbs:.1f} g　 ·　 **Fat** {fat:.1f} g")


def trend(day):
    dates = [day-timedelta(days=i) for i in reversed(range(7))]
    st.subheader("Last 7 days")
    st.bar_chart({"Date": [str(d) for d in dates], "kcal": [totals(d)[0] for d in dates]},
                 x="Date", y="kcal", height=205, color="#159787")
    st.caption("Empty days mean no entries. The current profile applies to all dates.")


def diary(day):
    st.subheader("🍽️  Food log")
    rows = log.get(str(day), [])
    choice = st.selectbox("Add or change an entry", range(len(rows)+1),
                          format_func=lambda i: f"{i}. {rows[i-1][0]} · {rows[i-1][1]}" if i else "New entry",
                          key=f"pick{day}_{len(rows)}")
    meal, name, count = rows[choice-1] if choice else ("Breakfast", "Roti", 1.)
    prefix = f"{day}_{choice}_{len(rows)}"
    meal = st.radio("Meal", meals, meals.index(meal), key=prefix+"m", horizontal=True)
    with st.container(border=True):
        left, right = st.columns([2, 3])
        category = left.selectbox("Browse by category", ["All foods", *CATEGORIES], key=prefix+"cat")
        options = CATEGORIES.get(category, foods)
        names = list(options) if category == "Recently logged" else sorted(options, key=str.casefold)
        name = right.selectbox(
            f"Search {len(names)} foods", names, names.index(name) if name in names else 0,
            format_func=lambda n: f"{n} · {foods[n][2]:g} kcal",
            key=prefix+"food"+category)
        unit, grams, kcal, protein, carbs, fat = foods[name]
        st.text(f"{name}  •  {unit}  •  {grams:g} g per serving")
        def convert_portion():
            if state[prefix+"mode"] == "Grams":
                state[prefix+"Grams"+name] = max(.001, state[prefix+"Servings"+name]*grams)
            else:
                state[prefix+"Servings"+name] = min(10000., max(.001, state[prefix+"Grams"+name]/grams))

        mode = st.radio("Measure by", ["Servings", "Grams"], horizontal=True,
                        key=prefix+"mode", on_change=convert_portion)
        quantity_key = prefix+mode+name
        if mode == "Servings":
            count = st.number_input("Number of servings", 0.001, 10000., None if quantity_key in state else float(count), .25,
                                    format="%.3f", key=quantity_key)
        else:
            weight = st.number_input("Weight in grams", min_value=0.001,
                                     value=None if quantity_key in state else max(.001, float(count*grams)), step=5., format="%.3f",
                                     key=quantity_key)
            count = weight / grams if weight else 0
        if not count or count > 10000 or count < .001:
            st.warning("Check the weight for this serving size.")
            return
        old = rows[choice-1] if choice else None
        previous = foods[old[1]][2]*old[2] if old else 0
        projected = totals(day)[0] - previous + kcal*count
        st.caption(f"PORTION PREVIEW   ·   {count:.3g} servings   ·   {grams*count:.1f} g")
        for col, label, value in zip(st.columns(4), ["Calories", "Protein", "Carbs", "Fat"],
                                     [kcal, protein, carbs, fat]):
            col.metric(label, f"{value*count:.1f}" + (" g" if label != "Calories" else ""),
                       border=True)
        st.markdown(f"**Daily total after saving**  ·  {projected:,.1f} kcal")
        target = calculate(db.get("profile"))
        if target:
            st.progress(min(1., max(0., projected/target[0])),
                        text=f"{projected/target[0]:.0%} of your daily estimate")
    if st.button("Save changes" if choice else "Add to diary", type="primary", width="stretch"):
        entry = [meal, name, count]
        if choice:
            rows[choice-1] = entry
        else:
            rows.append(entry)
        log[str(day)] = rows
        st.rerun()
    if choice and st.button("Delete selected entry", width="stretch"):
        rows.pop(choice-1)
        st.rerun()
    for group in meals:
        items = [(n,q) for m,n,q in rows if m == group]
        if items:
            subtotal = sum(foods[n][2]*q for n,q in items)
            st.markdown(f"#### {group} · {subtotal:,.1f} kcal")
            for n,q in items:
                st.text(f"{q:g} × {n}  ·  {foods[n][2]*q:.1f} kcal")


def catalogue():
    with st.form("custom", clear_on_submit=False):
        st.subheader("Add a custom food")
        name = st.text_input("Unique food name", max_chars=60).strip()
        portion = st.text_input("Portion, e.g. 1 bowl", max_chars=60).strip()
        values = [st.number_input(label, 0., 10000., step=.1) for label in
                  ["Portion weight (g)", "Calories (kcal)", "Protein (g)", "Carbs (g)", "Fat (g)"]]
        if st.form_submit_button("Save food", type="primary", width="stretch"):
            if not name or not portion or name.casefold() in {n.casefold() for n in foods}:
                st.error("Enter a new name and a portion.")
            elif not values[0] or sum(values[2:]) > values[0]+1:
                st.error("Check portion weight and macro amounts.")
            else:
                custom[name] = [portion, *values]
                st.rerun()
    st.dataframe([dict(zip(["Food","Serving","Grams","kcal","Protein g","Carbs g","Fat g"], [n,*v]))
                  for n,v in foods.items()], hide_index=True)


def ideas():
    st.caption("Optional Groq request. Only the selected topic is sent. No diary or profile details.")
    topic = st.selectbox("Cooking topic", ["Seasoning daal", "Adding crunch to kachumber", "Flavouring plain dahi"])
    if st.button("Generate a cooking idea", type="primary", width="stretch"):
        key = os.getenv("GROQ_API_KEY")
        try:
            key = st.secrets.get("GROQ_API_KEY", key)
        except FileNotFoundError:
            pass
        if not key:
            st.info("Add GROQ_API_KEY in Streamlit secrets to enable ideas.")
            return
        def request(path, body=None):
            req = Request("https://api.groq.com/openai/v1/"+path,
                          data=json.dumps(body).encode() if body else None,
                          headers={"Authorization":"Bearer "+key, "Content-Type":"application/json",
                                   "User-Agent":"Rozana/1.0"})
            with urlopen(req, timeout=15) as response:
                return json.load(response)
        try:
            available = {m["id"] for m in request("models")["data"]}
            model = next(m for m in ["llama-3.1-8b-instant","openai/gpt-oss-20b","llama-3.3-70b-versatile"]
                         if m in available)
            prompt = ("In two short sentences give a Pakistani cooking tip for "+topic+
                      ". Only culinary advice. No numbers, dieting, nutrition, health or weight advice.")
            reply = request("chat/completions", {"model":model, "messages":[{"role":"user","content":prompt}]})
            st.text(reply["choices"][0]["message"]["content"])
            st.caption("AI-generated · "+model)
        except (OSError, ValueError, KeyError, IndexError, StopIteration):
            st.warning("Ideas unavailable. Check your Groq key, model access and free-plan limits.")


st.markdown("<style>div.stButton button,div.stFormSubmitButton button{min-height:3rem}</style>",
            unsafe_allow_html=True)
st.markdown("""<style>
.stMainBlockContainer {max-width: 960px; padding-top: 3.7rem}
[data-testid="stMetric"] {background: linear-gradient(120deg,#18ad9217,#148ae008);border-radius:16px}
[data-testid="stMetricValue"] {font-size:clamp(1.15rem,2.4vw,1.75rem)}
div.stButton button[kind="primary"] {background:#087568;border-color:#087568;color:white}
div.stButton button[kind="primary"]:hover {background:#055e52}
</style>""", unsafe_allow_html=True)
st.title("🥣 Rozana")
st.caption("Your daily food diary  ·  Change light or dark mode under ⋮ → Settings → Theme.")
page = st.segmented_control("Section", ["Diary","Profile","Foods","Ideas"], default="Diary",
                            width="stretch", label_visibility="collapsed")
if page == "Profile":
    st.subheader("Daily energy estimate")
    st.caption("Mifflin–St Jeor · Activity factors and goal adjustments are estimates. "
               "The 1,800 kcal cutoff cannot guarantee adequate intake for you. Save changes before leaving.")
    profile()
elif page == "Foods":
    catalogue()
elif page == "Ideas":
    ideas()
else:
    day = st.date_input("Diary date", today, max_value=today)
    if day:
        dashboard(day)
        diary(day)
        trend(day)
st.divider()
st.caption("Portions are estimates. Oil, recipes and serving sizes vary. Use Foods for your own label values. "
           "Saved in this browser on this site only. Clearing site data deletes the diary. "
           "Avoid shared devices. Streamlit processes entries on the server during your session.")
