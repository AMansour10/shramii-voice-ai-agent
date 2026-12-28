"""Mock data only, as required: 10 visits tomorrow, 3 technicians,
4 customers on the waiting list."""

TECHNICIANS = [
    {"id": "T1", "name": "Ravi Kumar", "slots": ["09:00", "11:00", "14:00", "16:00"]},
    {"id": "T2", "name": "Amit Singh", "slots": ["09:00", "11:00", "14:00", "16:00"]},
    {"id": "T3", "name": "Suresh Yadav", "slots": ["09:00", "11:00"]},
]

VISITS = [
    {"visit_id": "V01", "customer": "Priya Sharma", "phone": "+91-9000000001",
     "appliance": "washing machine", "slot": "09:00", "technician": "T1"},
    {"visit_id": "V02", "customer": "Rahul Verma", "phone": "+91-9000000002",
     "appliance": "refrigerator", "slot": "11:00", "technician": "T1"},
    {"visit_id": "V03", "customer": "Anita Gupta", "phone": "+91-9000000003",
     "appliance": "air conditioner", "slot": "14:00", "technician": "T1"},
    {"visit_id": "V04", "customer": "Vikram Patel", "phone": "+91-9000000004",
     "appliance": "water purifier", "slot": "16:00", "technician": "T1"},
    {"visit_id": "V05", "customer": "Sneha Reddy", "phone": "+91-9000000005",
     "appliance": "microwave", "slot": "09:00", "technician": "T2"},
    {"visit_id": "V06", "customer": "Arjun Mehta", "phone": "+91-9000000006",
     "appliance": "washing machine", "slot": "11:00", "technician": "T2"},
    {"visit_id": "V07", "customer": "Kavita Joshi", "phone": "+91-9000000007",
     "appliance": "refrigerator", "slot": "14:00", "technician": "T2"},
    {"visit_id": "V08", "customer": "Manish Tiwari", "phone": "+91-9000000008",
     "appliance": "air conditioner", "slot": "16:00", "technician": "T2"},
    {"visit_id": "V09", "customer": "Divya Nair", "phone": "+91-9000000009",
     "appliance": "geyser", "slot": "09:00", "technician": "T3"},
    {"visit_id": "V10", "customer": "Rohit Malhotra", "phone": "+91-9000000010",
     "appliance": "chimney", "slot": "11:00", "technician": "T3"},
]

WAITING_LIST = [
    {"customer": "Neha Kapoor", "phone": "+91-9000000011", "appliance": "washing machine"},
    {"customer": "Sanjay Bose", "phone": "+91-9000000012", "appliance": "refrigerator"},
    {"customer": "Pooja Iyer", "phone": "+91-9000000013", "appliance": "air conditioner"},
    {"customer": "Karan Malhotra", "phone": "+91-9000000014", "appliance": "microwave"},
]
