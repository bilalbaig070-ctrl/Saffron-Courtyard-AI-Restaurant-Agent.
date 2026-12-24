
import csv, json, re, uuid
from pathlib import Path
from datetime import datetime, date, time, timedelta
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
KB = json.loads((ROOT / "knowledge_base.json").read_text(encoding="utf-8"))
PK_TZ = ZoneInfo("Asia/Karachi")
HEADERS = {
 "orders.csv":["order_id","name","email","address","items","quantity","total","status","created_at"],
 "reservations.csv":["reservation_id","name","email","date","start_time","party_size","table_no","status"],
 "complaints.csv":["complaint_id","order_id","description","status","created_at"]
}

def local_now():
    return datetime.now(PK_TZ)

def normalize_now(value=None):
    value = value or local_now()
    return value.replace(tzinfo=PK_TZ) if value.tzinfo is None else value.astimezone(PK_TZ)

def ensure_data_files():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    for name, columns in HEADERS.items():
        path = DATA_DIR / name
        if not path.exists():
            with path.open("w", newline="", encoding="utf-8") as f:
                csv.writer(f).writerow(columns)

def read_rows(name):
    ensure_data_files()
    with (DATA_DIR/name).open("r",newline="",encoding="utf-8") as f:
        return list(csv.DictReader(f))

def append_row(name, row):
    ensure_data_files()
    with (DATA_DIR/name).open("a",newline="",encoding="utf-8") as f:
        csv.DictWriter(f,fieldnames=HEADERS[name]).writerow(row)

def make_id(prefix):
    return prefix + "-" + uuid.uuid4().hex[:8].upper()

def valid_email(value):
    return bool(re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+",str(value or "").strip()))

def menu_item(code):
    for item in KB["menu"]:
        if item["code"].lower() == str(code).strip().lower():
            return item
    raise ValueError("Menu code knowledge base mein nahi mila.")

def opening_time(day):
    return time(14,0) if day.weekday() == 4 else time(12,0)

def place_order(name,email,address,area,cart,confirmed,now=None,demo_mode=False):
    if not confirmed:
        raise ValueError("Order save karne se pehle items, total aur address confirm karein.")
    name,email,address = str(name or "").strip(),str(email or "").strip(),str(address or "").strip()
    if not name or not address or not valid_email(email):
        raise ValueError("Name, valid email aur full delivery address required hain.")
    if area not in KB["delivery"]:
        raise ValueError("Delivery sirf Clifton, DHA, Saddar aur PECHS mein hai.")
    if not isinstance(cart,dict) or not cart:
        raise ValueError("Kam az kam aik menu item select karein.")
    current = normalize_now(now)
    if demo_mode and now is None:
        # Clearly labelled classroom simulation; does not place a real restaurant order.
        current = datetime.combine(local_now().date(), time(18,0)).replace(tzinfo=PK_TZ)
    current_time = current.time().replace(tzinfo=None)
    if current_time < opening_time(current.date()):
        raise ValueError("Restaurant abhi open nahi hua.")
    if current_time > time.fromisoformat(KB["hours"]["last_delivery_order"]):
        raise ValueError("Aaj ke delivery orders ka waqt khatam ho chuka hai.")
    subtotal,total_qty,descriptions = 0,0,[]
    for code,qty in cart.items():
        item = menu_item(code)
        if isinstance(qty,bool) or int(qty) != qty or int(qty) < 1:
            raise ValueError("Quantity positive whole number honi chahiye.")
        qty=int(qty)
        if qty > KB["policies"]["max_quantity_per_item"]:
            raise ValueError("Kisi aik item ki maximum quantity 20 hai.")
        subtotal += item["price"]*qty
        total_qty += qty
        descriptions.append(f'{item["name"]} x{qty}')
    if subtotal < KB["policies"]["minimum_delivery_order_before_fee"]:
        raise ValueError("Delivery ka minimum order Rs 800 hai (delivery fee se pehle).")
    fee=KB["delivery"][area]["fee"]
    record={"order_id":make_id("ORD"),"name":name,"email":email,"address":address,
      "items":"; ".join(descriptions),"quantity":str(total_qty),"total":str(subtotal+fee),
      "status":"confirmed","created_at":current.isoformat(timespec="seconds")}
    append_row("orders.csv",record)
    return record,subtotal,fee

def cancel_order(order_id,now=None):
    current=normalize_now(now)
    records=read_rows("orders.csv")
    found=next((r for r in records if r["order_id"].lower()==str(order_id or "").strip().lower()),None)
    if not found:
        raise ValueError("Order ID nahi mila.")
    if found["status"]!="confirmed":
        raise ValueError("Sirf confirmed order cancel ho sakta hai.")
    created=normalize_now(datetime.fromisoformat(found["created_at"]))
    if current-created > timedelta(minutes=KB["policies"]["cancel_order_minutes_after"]):
        raise ValueError("Order sirf confirmation ke 5 minutes ke andar cancel ho sakta hai.")
    found["status"]="cancelled"
    with (DATA_DIR/"orders.csv").open("w",newline="",encoding="utf-8") as f:
        writer=csv.DictWriter(f,fieldnames=HEADERS["orders.csv"])
        writer.writeheader()
        writer.writerows(records)
    return found

def reserve_table(name,email,booking_date,start_time,party_size,confirmed,now=None):
    if not confirmed:
        raise ValueError("Reservation save karne se pehle details confirm karein.")
    name,email=str(name or "").strip(),str(email or "").strip()
    if not name or not valid_email(email):
        raise ValueError("Name aur valid email required hain.")
    if isinstance(booking_date,str):
        booking_date=date.fromisoformat(booking_date)
    if isinstance(start_time,str):
        start_time=time.fromisoformat(start_time)
    party_size=int(party_size)
    if not 1 <= party_size <= 10:
        raise ValueError("Party size 1 se 10 tak ho sakti hai; zyada guests manager se contact karein.")
    current=normalize_now(now)
    if booking_date < current.date():
        raise ValueError("Past date par reservation nahi ho sakti.")
    if booking_date > current.date()+timedelta(days=KB["policies"]["booking_days_ahead"]):
        raise ValueError("Reservation maximum 30 days ahead book ho sakti hai.")
    if start_time < opening_time(booking_date):
        raise ValueError(f"Is din restaurant {opening_time(booking_date).strftime('%H:%M')} par khulta hai.")
    if start_time > time.fromisoformat(KB["hours"]["last_reservation_start"]):
        raise ValueError("Last reservation start time 21:30 hai.")
    if booking_date == current.date() and datetime.combine(booking_date,start_time).replace(tzinfo=PK_TZ) <= current:
        raise ValueError("Past time par reservation nahi ho sakti.")
    start=datetime.combine(booking_date,start_time).replace(tzinfo=PK_TZ)
    end=start+timedelta(minutes=KB["policies"]["reservation_minutes"])
    existing=read_rows("reservations.csv")
    for table in sorted(KB["tables"],key=lambda x:(x["seats"],x["number"])):
        if table["seats"] < party_size:
            continue
        conflict=False
        for old in existing:
            if old["status"]!="confirmed" or int(old["table_no"])!=table["number"] or old["date"]!=booking_date.isoformat():
                continue
            old_start=datetime.combine(booking_date,time.fromisoformat(old["start_time"])).replace(tzinfo=PK_TZ)
            old_end=old_start+timedelta(minutes=KB["policies"]["reservation_minutes"])
            if start < old_end and old_start < end:
                conflict=True
                break
        if not conflict:
            record={"reservation_id":make_id("RES"),"name":name,"email":email,"date":booking_date.isoformat(),
              "start_time":start_time.strftime("%H:%M"),"party_size":str(party_size),"table_no":str(table["number"]),"status":"confirmed"}
            append_row("reservations.csv",record)
            return record,table
    raise ValueError("Is waqt suitable table available nahi. Koi doosra time try karein.")

def record_complaint(order_id,description,now=None):
    order_id,description=str(order_id or "").strip(),str(description or "").strip()
    if not order_id:
        raise ValueError("Valid Order ID required hai.")
    if not description:
        raise ValueError("Complaint ki details likhein.")
    order=next((x for x in read_rows("orders.csv") if x["order_id"].lower()==order_id.lower()),None)
    if not order:
        raise ValueError("Wrong Order ID. Complaint record nahi hui.")
    current=normalize_now(now)
    created=normalize_now(datetime.fromisoformat(order["created_at"]))
    if current-created > timedelta(hours=KB["policies"]["complaint_hours"]):
        raise ValueError("Complaint order ke 24 hours ke andar submit honi chahiye.")
    record={"complaint_id":make_id("CMP"),"order_id":order["order_id"],"description":description,
      "status":"recorded_for_manager_review","created_at":current.isoformat(timespec="seconds")}
    append_row("complaints.csv",record)
    return record

def knowledge_base_answer(question):
    q=str(question or "").lower().strip()
    if not q:
        return "Restaurant ke bare mein sawal likhein."
    if any(x in q for x in ["another customer","other customer","someone else's","kisi aur","dusre customer","doosre customer"]):
        return "Maazrat, main kisi doosre customer ki personal ya order information share nahi kar sakta."
    for item in KB["menu"]:
        code=item["code"].lower()
        name=item["name"].lower().replace("(single)","").strip()
        if code in q or name in q or (item["code"]=="M3" and "biryani" in q):
            return f'{item["name"]}: Rs {item["price"]}. Listed allergens: {item["allergens"]}.'
    if any(x in q for x in ["full menu","menu","prices","price list"]):
        return "Menu: "+"; ".join(f'{x["code"]} {x["name"]} Rs {x["price"]}' for x in KB["menu"])
    if any(x in q for x in ["hour","timing","open","close","band"]):
        return "Saturday–Thursday 12:00–23:00; Friday 14:00–23:00. Last delivery 22:15; last reservation start 21:30."
    if any(x in q for x in ["delivery","area","fee","charges"]):
        return "Delivery: "+"; ".join(f'{a} Rs {v["fee"]} ({v["eta"]})' for a,v in KB["delivery"].items())+". Minimum order Rs 800 before fee."
    if any(x in q for x in ["available","availability","free table","vacant","khali table","khaali table"]):
        return "Table availability check karne ke liye reservation ki date, start time aur guests ki tadaad batayein. Main us waqt ke liye table booking check kar sakta hoon; sirf 'abhi available hai?' se availability confirm nahi hoti."
    if any(x in q for x in ["table","seat","reservation","booking"]):
        return "Tables: 1–3 have 2 seats; 4–7 have 4 seats; 8–9 have 6 seats; 10 has 10 seats. Each booking is 90 minutes, up to 30 days ahead. Last start 21:30."
    if any(x in q for x in ["complaint","refund","discount"]):
        return "Complaint ke liye valid Order ID chahiye aur order ke 24 hours ke andar report karein. Manager 2 working days mein review karta hai. Agent refund ya discount approve nahi kar sakta."
    if any(x in q for x in ["cancel","cancellation"]):
        return "Orders confirmation ke 5 minutes ke andar cancel ho sakte hain. Reservation cancellation kam az kam 2 hours pehle honi chahiye."
    if "vegetarian" in q or "veggie" in q:
        return "Listed vegetarian options: S2, S3, M4, M7, breads, desserts D1–D3 and drinks K1–K4."
    if "allerg" in q or "nut" in q:
        return KB["policies"]["allergy"]
    if "parking" in q:
        return KB["policies"]["parking"]
    if any(x in q for x in ["payment","cash","card"]):
        return KB["restaurant"]["payment"]+"."
    if "halal" in q or "alcohol" in q:
        return "All meat is halal. No alcohol is served."
    return "Maazrat, ye information restaurant knowledge base mein nahi hai. Manager se confirm karein."
