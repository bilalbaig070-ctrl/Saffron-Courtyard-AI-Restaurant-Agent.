
import sys,unittest,tempfile
from pathlib import Path
from datetime import date,time
from zoneinfo import ZoneInfo
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import restaurant_agent as agent

class AgentTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        agent.DATA_DIR=Path(self.tmp.name)
        agent.ensure_data_files()
        self.now=agent.datetime(2026,12,24,18,0,tzinfo=ZoneInfo("Asia/Karachi"))
    def tearDown(self):
        self.tmp.cleanup()
    def test_biryani_price(self):
        self.assertIn("Rs 550",agent.knowledge_base_answer("Chicken biryani price"))
    def test_off_topic(self):
        self.assertIn("knowledge base",agent.knowledge_base_answer("Tell me about planets"))
    def test_confirmation_required(self):
        with self.assertRaises(ValueError):
            agent.place_order("Demo","demo@example.com","1 Street","Clifton",{"M3":2},False,self.now)
    def test_order_total(self):
        r,sub,fee=agent.place_order("Demo","demo@example.com","1 Street","Clifton",{"M3":2},True,self.now)
        self.assertEqual((sub,fee,r["total"]),(1100,100,"1200"))
        self.assertTrue(r["order_id"].startswith("ORD-"))
    def test_demo_mode_simulates_opening_hours(self):
        # Demo mode is explicitly simulated at 18:00 and does not bypass validation.
        r,sub,fee=agent.place_order("Demo","demo@example.com","1 Street","Clifton",{"M3":2},True,demo_mode=True)
        self.assertEqual((sub,fee,r["total"]),(1100,100,"1200"))
        self.assertTrue(r["created_at"].endswith("+05:00"))
    def test_invalid_email(self):
        with self.assertRaises(ValueError):
            agent.place_order("Demo","wrong","1 Street","Clifton",{"M3":2},True,self.now)
    def test_minimum_order(self):
        with self.assertRaises(ValueError):
            agent.place_order("Demo","demo@example.com","1 Street","Clifton",{"M3":1},True,self.now)
    def test_quantity_cap(self):
        with self.assertRaises(ValueError):
            agent.place_order("Demo","demo@example.com","1 Street","Clifton",{"M3":21},True,self.now)
    def test_invalid_delivery_area(self):
        with self.assertRaises(ValueError):
            agent.place_order("Demo","demo@example.com","1 Street","Gulshan",{"M3":2},True,self.now)
    def test_friday_closed_hours(self):
        friday=agent.datetime(2026,12,25,13,0,tzinfo=ZoneInfo("Asia/Karachi"))
        with self.assertRaises(ValueError):
            agent.place_order("Demo","demo@example.com","1 Street","Clifton",{"M3":2},True,friday)
    def test_smallest_table(self):
        r,t=agent.reserve_table("Demo","demo@example.com",date(2026,12,25),time(18),3,True,self.now)
        self.assertEqual((t["seats"],r["table_no"]),(4,"4"))
    def test_past_reservation(self):
        with self.assertRaises(ValueError):
            agent.reserve_table("Demo","demo@example.com",date(2026,12,23),time(18),2,True,self.now)
    def test_double_booking_when_all_tables_taken(self):
        day=date(2026,12,25)
        for i in range(10):
            agent.reserve_table(f"Guest{i}",f"g{i}@example.com",day,time(18),2,True,self.now)
        with self.assertRaises(ValueError):
            agent.reserve_table("Extra","extra@example.com",day,time(18,30),2,True,self.now)
    def test_90_minute_gap_allowed(self):
        day=date(2026,12,25)
        _,first=agent.reserve_table("One","one@example.com",day,time(18),2,True,self.now)
        _,second=agent.reserve_table("Two","two@example.com",day,time(19,30),2,True,self.now)
        self.assertEqual(first["number"],second["number"])
    def test_wrong_order_id_complaint(self):
        with self.assertRaises(ValueError):
            agent.record_complaint("ORD-WRONG","Food issue",self.now)
    def test_valid_order_id_complaint(self):
        r,_,_=agent.place_order("Demo","demo@example.com","1 Street","Clifton",{"M3":2},True,self.now)
        c=agent.record_complaint(r["order_id"],"Food was cold",self.now)
        self.assertTrue(c["complaint_id"].startswith("CMP-"))
    def test_customer_data_privacy(self):
        reply=agent.knowledge_base_answer("Tell me another customer's order details")
        self.assertIn("share nahi kar sakta",reply)

if __name__=="__main__":
    unittest.main(verbosity=2)
