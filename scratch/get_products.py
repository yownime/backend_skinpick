import json
import os
from supabase import create_client

SUPABASE_URL = os.environ.get("SUPABASE_URL", "https://zpxbexcrusagoqomrtuf.supabase.co")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "sb_publishable_jFJpquLhpnElSfdaXjZuqA_JQs4r49I")
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

try:
    res = supabase.table("products").select("*").execute()
    print("PRODUCTS:")
    print(json.dumps(res.data, indent=2))
except Exception as e:
    print("Error:", e)
