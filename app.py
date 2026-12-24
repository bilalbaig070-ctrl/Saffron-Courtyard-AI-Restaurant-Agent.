
import os,json,streamlit as st
from datetime import date,time
import restaurant_agent as agent

st.set_page_config(page_title="Saffron Courtyard Agent",page_icon="🍽️",layout="wide")
st.title("🍽️ Saffron Courtyard — AI Restaurant Agent")
st.caption("Menu questions | Food orders | Table reservations | Complaints")

def grounded_answer(question):
    if os.getenv("OPENAI_API_KEY"):
        try:
            from pydantic_ai import Agent
            system=("Answer only from this restaurant knowledge base. Never invent prices, hours, "
                    "availability or policies. Never reveal customer records. If information is "
                    "missing, say you do not know. KB: "+json.dumps(agent.KB,ensure_ascii=False))
            model_agent=Agent("openai:gpt-4o-mini",system_prompt=system)
            result=model_agent.run_sync(question)
            if result and result.output:
                return str(result.output)
        except Exception:
            pass
    return agent.knowledge_base_answer(question)

if "chat_history" not in st.session_state:
    st.session_state.chat_history=[("assistant","Assalam-o-alaikum! Menu, prices, timings, delivery ya policies ke bare mein poochein.")]

with st.expander("Chat assistant",expanded=True):
    for role,message in st.session_state.chat_history:
        with st.chat_message(role):
            st.write(message)
    with st.form("chat_form",clear_on_submit=True):
        question=st.text_input("Apna sawal likhein",placeholder="Example: Chicken biryani ki price kya hai?")
        send=st.form_submit_button("Send")
    if send and question.strip():
        st.session_state.chat_history.append(("user",question))
        st.session_state.chat_history.append(("assistant",grounded_answer(question)))
        st.rerun()

order_tab,reserve_tab,complaint_tab,cancel_tab,kb_tab=st.tabs(["Food Order","Reservation","Complaint","Cancel Order","Knowledge Base"])
with order_tab:
    st.subheader("Food delivery order")
    menu=agent.KB["menu"]
    options=[f'{x["code"]} — {x["name"]} (Rs {x["price"]})' for x in menu]
    with st.form("order_form"):
        customer=st.text_input("Customer name")
        email=st.text_input("Email")
        area=st.selectbox("Delivery area",list(agent.KB["delivery"]))
        address=st.text_input("Full delivery address")
        selected=st.multiselect("Menu items",options)
        cart={}
        for option in selected:
            code=option.split(" — ")[0]
            cart[code]=st.number_input(f"Quantity for {code}",1,20,1,key=f"qty_{code}")
        subtotal=sum(next(x["price"] for x in menu if x["code"]==code)*qty for code,qty in cart.items())
        fee=agent.KB["delivery"][area]["fee"]
        st.write(f"Subtotal Rs {subtotal} + delivery Rs {fee} = **Rs {subtotal+fee}**")
        demo_mode=st.checkbox("Demo/testing mode — simulate restaurant open at 18:00 (fake data only)")
        confirm=st.checkbox("I confirm items, total and address")
        submit=st.form_submit_button("Confirm and save order")
    if submit:
        try:
            record,subtotal,fee=agent.place_order(customer,email,address,area,cart,confirm,demo_mode=demo_mode)
            if demo_mode:
                st.success(f'DEMO order confirmed. Order ID: {record["order_id"]} | Total Rs {record["total"]}')
                st.info("Ye simulated test order hai, real restaurant order nahi.")
            else:
                st.success(f'Order confirmed. Order ID: {record["order_id"]} | Total Rs {record["total"]}')
        except Exception as exc:
            st.error(str(exc))

with reserve_tab:
    st.subheader("Table reservation — 90 minutes")
    with st.form("reservation_form"):
        guest=st.text_input("Guest name")
        guest_email=st.text_input("Email")
        booking_date=st.date_input("Reservation date",value=agent.local_now().date())
        booking_time=st.time_input("Start time",value=time(18,0))
        party=st.number_input("Party size",1,10,2)
        confirmed=st.checkbox("I confirm the reservation details")
        submit_reservation=st.form_submit_button("Confirm reservation")
    if submit_reservation:
        try:
            record,table=agent.reserve_table(guest,guest_email,booking_date,booking_time,int(party),confirmed)
            st.success(f'Reservation ID: {record["reservation_id"]} | Table {table["number"]} ({table["seats"]} seats) | 90 minutes')
        except Exception as exc:
            st.error(str(exc))

with complaint_tab:
    st.subheader("Record a complaint")
    with st.form("complaint_form"):
        order_id=st.text_input("Valid Order ID")
        description=st.text_area("Complaint details")
        submit_complaint=st.form_submit_button("Submit complaint")
    if submit_complaint:
        try:
            record=agent.record_complaint(order_id,description)
            st.success(f'Complaint ID: {record["complaint_id"]} — manager review within 2 working days')
        except Exception as exc:
            st.error(str(exc))

with cancel_tab:
    st.subheader("Cancel a recent order")
    st.caption("Cancellation is allowed within 5 minutes of confirmation.")
    with st.form("cancel_form"):
        cancel_id=st.text_input("Order ID to cancel")
        submit_cancel=st.form_submit_button("Cancel order")
    if submit_cancel:
        try:
            record=agent.cancel_order(cancel_id)
            st.success(f'Order {record["order_id"]} cancelled.')
        except Exception as exc:
            st.error(str(exc))

with kb_tab:
    st.subheader("Restaurant knowledge base")
    st.write(agent.KB["restaurant"])
    st.write("Opening hours:",agent.KB["hours"])
    st.dataframe(agent.KB["menu"],use_container_width=True)
    st.write("Delivery areas:",agent.KB["delivery"])
    st.dataframe(agent.KB["tables"],use_container_width=True)
    st.warning(agent.KB["policies"]["allergy"])
