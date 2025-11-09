import os
from datetime import datetime
from django.shortcuts import render, redirect
from django.conf import settings

import firebase_admin
from firebase_admin import credentials, db

# --- Firebase initialization ---
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
cred_path = os.path.join(settings.BASE_DIR, 'secrets', 'serviceAccountKey.json')
if not firebase_admin._apps:
    cred = credentials.Certificate(cred_path)
    firebase_admin.initialize_app(cred, {
        'databaseURL': 'https://mess-management-online-py-default-rtdb.asia-southeast1.firebasedatabase.app'
    })

# ---------------- AUTH ---------------- #
def login_view(request):
    ref = db.reference("users")
    error_message = None

    if request.method == "POST":
        email = request.POST.get("email", "").strip()
        password = request.POST.get("password", "")

        all_users = ref.get() or {}
        user_key = None
        user_data = None
        # find user by email
        for key, val in all_users.items():
            if val.get("email") == email:
                user_key = key
                user_data = val
                break

        if user_data and user_data.get("password") == password:
            request.session["user"] = email
            request.session["name"] = user_data.get("name")
            return redirect("dhokbabana")
        else:
            error_message = "Invalid email or password!"

    return render(request, "auth_login.html", {"error_message": error_message})

def register_view(request):
    ref = db.reference("users")
    error_message = None

    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        email = request.POST.get("email", "").strip()
        password = request.POST.get("password", "")

        name_key = name.replace(" ", "_").replace(".", "_")

        if not name or not email or not password:
            error_message = "All fields are required."
        elif ref.child(name_key).get():
            error_message = "User already exists!"
        else:
            ref.child(name_key).set({
                "name": name,
                "email": email,
                "password": password
            })
            request.session["user"] = email
            request.session["name"] = name
            return redirect("login")

    return render(request, "auth_register.html", {"error_message": error_message})

# ---------------- DHOKBABANA ---------------- #
def dhokbabana_view(request):
    if "user" not in request.session or "name" not in request.session:
        return redirect("login")

    email = request.session["user"]
    name = request.session["name"]
    name_key = name.replace(" ", "_").replace(".", "_")

    users_ref = db.reference("users")
    messes_ref = db.reference("messes")

    user_data = users_ref.child(name_key).get()
    if user_data:
        existing_mess = user_data.get("messId")
        existing_role = user_data.get("role")
        if existing_mess and existing_role:
            return redirect("dashboard")

    if request.method == "POST":
        role = request.POST.get("role")
        mess_id = request.POST.get("mess_id", "").strip()

        if not role or not mess_id:
            return render(request, "dhokbabana.html", {"error": "Please select role and enter a Mess ID."})

        # --- MANAGER CREATES NEW MESS ---
        if role == "manager":
            if messes_ref.child(mess_id).get():
                return render(request, "dhokbabana.html", {"error": "Mess ID already exists!"})

            mess_data = {
                f"{mess_id}_Meals": 0,
                f"{mess_id}_Cash": 0,
                f"{mess_id}_Expense": 0,
                "Members": {
                    name_key: {"name": name, "role": role, "serial": 1}
                },
                f"{mess_id}_{name_key}_Meals": 0,
                f"{mess_id}_{name_key}_Cash": 0,
                f"{mess_id}_{name_key}_Expense": 0,
                "UpdateHistory": {}
            }

            messes_ref.child(mess_id).set(mess_data)
            users_ref.child(name_key).update({
                "email": email,
                "role": role,
                "messId": mess_id,
                "serial": 1
            })

            request.session["mess_id"] = mess_id
            return redirect("dashboard")

        # --- MEMBER JOINS EXISTING MESS ---
        elif role == "member":
            mess = messes_ref.child(mess_id).get()
            if not mess:
                return render(request, "dhokbabana.html", {"error": "Mess ID does not exist!"})

            members = mess.get("Members", {})
            serial = len(members) + 1

            messes_ref.child(mess_id).child("Members").child(name_key).set({
                "name": name,
                "role": role,
                "serial": serial
            })
            messes_ref.child(mess_id).update({
                f"{mess_id}_{name_key}_Meals": 0,
                f"{mess_id}_{name_key}_Cash": 0,
                f"{mess_id}_{name_key}_Expense": 0,
            })
            users_ref.child(name_key).update({
                "email": email,
                "role": role,
                "messId": mess_id,
                "serial": serial
            })

            request.session["mess_id"] = mess_id
            return redirect("dashboard")

    return render(request, "dhokbabana.html")


# ---------------- DASHBOARD ---------------- #
# ---------------- DASHBOARD ---------------- #
def dashboard_view(request):
    if "user" not in request.session or "name" not in request.session:
        return redirect("login")

    name = request.session["name"]
    name_key = name.replace(" ", "_").replace(".", "_")
    users_ref = db.reference("users")
    messes_ref = db.reference("messes")

    user_data = users_ref.child(name_key).get() or {}
    if not user_data.get("messId"):
        return redirect("dhokbabana")

    mess_id = user_data["messId"]
    role = user_data.get("role", "member")
    mess_ref = messes_ref.child(mess_id)
    mess_data = mess_ref.get() or {}
    members = mess_data.get("Members", {}) or {}

    # totals
    total_meals = total_cash = total_expense = 0.0
    for mkey in members.keys():
        total_meals += float(mess_data.get(f"{mess_id}_{mkey}_Meals", 0) or 0)
        total_cash += float(mess_data.get(f"{mess_id}_{mkey}_Cash", 0) or 0)
        total_expense += float(mess_data.get(f"{mess_id}_{mkey}_Expense", 0) or 0)

    meal_rate = (total_expense / total_meals) if total_meals else 0.0
    mess_balance = total_cash - total_expense

    # individual list
    individual_data = []
    for mkey, member in members.items():
        meals = float(mess_data.get(f"{mess_id}_{mkey}_Meals", 0) or 0)
        cash = float(mess_data.get(f"{mess_id}_{mkey}_Cash", 0) or 0)
        expense = float(mess_data.get(f"{mess_id}_{mkey}_Expense", 0) or 0)
        individual_cost = meals * meal_rate
        balance = cash - individual_cost
        individual_data.append({
            "name": member.get("name"),
            "role": member.get("role", "member"),
            "meals": meals,
            "cash": cash,
            "expense": expense,
            "individual_cost": individual_cost,
            "balance": balance,
            "key": mkey
        })

    # ✅ Filter only members (non-managers) for Remove dropdown
    non_manager_members = [m for m in individual_data if m["role"] != "manager"]

    # update history
    raw_history = mess_data.get("UpdateHistory") or {}
    try:
        sorted_updates = sorted(
            raw_history.items(),
            key=lambda x: x[1].get("timestamp", x[1].get("date", "")),
            reverse=True
        )
    except Exception:
        sorted_updates = list(raw_history.items())

    message = request.session.pop("msg", None)

    context = {
        "username": name,
        "role": role,
        "mess_id": mess_id,
        "members": members,
        "individual_data": individual_data,
        "non_manager_members": non_manager_members,   # ✅ added
        "totals": {
            "meals": total_meals,
            "cash": total_cash,
            "expense": total_expense,
            "meal_rate": meal_rate,
            "balance": mess_balance,
        },
        "meal_rate": meal_rate,   # ✅ so {{ meal_rate }} works
        "update_history": sorted_updates,
        "message": message,
        "today": datetime.now().strftime("%Y-%m-%d"),
    }

    # POST handling (manager actions) with PRG
    if request.method == "POST":
        action = request.POST.get("action")
        today = request.POST.get("date") or datetime.now().strftime("%Y-%m-%d")

        if role != "manager":
            request.session["msg"] = "Only manager can perform this action."
            return redirect("dashboard")

        # Reset Mess: create a *new* mess id (archive old mess data intact)
        if action == "reset_mess":
            new_mess_id = (request.POST.get("new_mess_id") or "").strip()
            if not new_mess_id:
                request.session["msg"] = "Enter a new Mess ID."
                return redirect("dashboard")
            if new_mess_id == mess_id:
                request.session["msg"] = "New Mess ID must differ from current."
                return redirect("dashboard")
            if messes_ref.child(new_mess_id).get():
                request.session["msg"] = f"Mess ID '{new_mess_id}' already exists."
                return redirect("dashboard")

            # create fresh mess data with same members but zeroed counters and empty history
            new_mess = {
                f"{new_mess_id}_Meals": 0,
                f"{new_mess_id}_Cash": 0,
                f"{new_mess_id}_Expense": 0,
                "Members": {},
                "UpdateHistory": {}
            }
            for mkey, member in members.items():
                new_mess["Members"][mkey] = member
                new_mess[f"{new_mess_id}_{mkey}_Meals"] = 0
                new_mess[f"{new_mess_id}_{mkey}_Cash"] = 0
                new_mess[f"{new_mess_id}_{mkey}_Expense"] = 0

            messes_ref.child(new_mess_id).set(new_mess)

            # update all users to point to new mess id
            for mkey in members.keys():
                db.reference("users").child(mkey).update({"messId": new_mess_id})

            # update session
            request.session["mess_id"] = new_mess_id
            request.session["msg"] = f"Mess reset succeeded. New Mess ID: {new_mess_id}"
            return redirect("dashboard")

        # Update Meals/Cash/Expense
        if action in ("Meals", "Cash", "Expense"):
            target_name = request.POST.get("target_name") or ""
            try:
                amount = float(request.POST.get("amount") or 0)
            except Exception:
                amount = 0.0

            if not target_name:
                request.session["msg"] = "Select a member."
                return redirect("dashboard")
            if amount <= 0:
                request.session["msg"] = "Amount must be positive."
                return redirect("dashboard")

            tkey = target_name.replace(" ", "_").replace(".", "_")
            field = f"{mess_id}_{tkey}_{action}"
            current = float(mess_ref.child(field).get() or 0)
            new_total = current + amount
            mess_ref.update({field: new_total})

            # push history
            mess_ref.child("UpdateHistory").push({
                "user": name,
                "target": target_name,
                "action": action,
                "amount": amount,
                "date": today,
                "timestamp": datetime.now().timestamp()
            })
            request.session["msg"] = f"{action} updated for {target_name}."
            return redirect("dashboard")

        # Undo update
        if action == "undo":
            update_key = request.POST.get("update_key") or ""
            if not update_key:
                request.session["msg"] = "No update selected."
                return redirect("dashboard")
            undo_item = mess_ref.child("UpdateHistory").child(update_key).get()
            if not undo_item:
                request.session["msg"] = "Update not found."
                return redirect("dashboard")

            t_name = undo_item.get("target")
            act = undo_item.get("action")
            try:
                amt = float(undo_item.get("amount") or 0)
            except Exception:
                amt = 0.0

            if not t_name or not act:
                request.session["msg"] = "Invalid update entry."
                return redirect("dashboard")

            tkey = t_name.replace(" ", "_").replace(".", "_")
            field = f"{mess_id}_{tkey}_{act}"
            current = float(mess_ref.child(field).get() or 0)
            new_total = max(current - amt, 0.0)
            mess_ref.update({field: new_total})
            mess_ref.child("UpdateHistory").child(update_key).delete()
            request.session["msg"] = f"Undo applied for {t_name} ({act} {amt})."
            return redirect("dashboard")

        # Change role
        if action == "change_role":
            target_name = request.POST.get("target_name")
            new_role = request.POST.get("new_role")
            if not target_name or not new_role:
                request.session["msg"] = "Select member and role."
                return redirect("dashboard")
            tkey = target_name.replace(" ", "_").replace(".", "_")
            mess_ref.child("Members").child(tkey).update({"role": new_role})
            users_ref.child(tkey).update({"role": new_role})
            request.session["msg"] = f"{target_name}'s role changed to {new_role}."
            return redirect("dashboard")

        # Remove member (manager)
        if action == "remove_member":
            target_name = request.POST.get("target_name") or ""
            if not target_name:
                request.session["msg"] = "Select a member to remove."
                return redirect("dashboard")
            tkey = target_name.replace(" ", "_").replace(".", "_")
            # delete member entry and per-member fields
            mess_ref.child("Members").child(tkey).delete()
            for f in (f"{mess_id}_{tkey}_Meals", f"{mess_id}_{tkey}_Cash", f"{mess_id}_{tkey}_Expense"):
                try:
                    mess_ref.child(f).delete()
                except Exception:
                    pass
            users_ref.child(tkey).update({"messId": None, "role": None, "serial": None})
            request.session["msg"] = f"{target_name} removed from mess."
            return redirect("dashboard")
        

    return render(request, "dashboard.html", context)


def change_mess_view(request):
    if "user" not in request.session or "name" not in request.session:
        return redirect("login")

    name = request.session["name"]
    name_key = name.replace(" ", "_").replace(".", "_")
    users_ref = db.reference("users")

    # Remove the user's current mess id and role
    users_ref.child(name_key).update({
        "messId": None,
        "role": None
    })

    # Redirect to join/create page
    return redirect("dhokbabana")



# ---------------- VIEW MESS ---------------- #
def view_mess_view(request):
    if "user" not in request.session or "name" not in request.session:
        return redirect("login")

    name = request.session["name"]
    name_key = name.replace(" ", "_").replace(".", "_")
    users_ref = db.reference("users")
    messes_ref = db.reference("messes")

    all_messes = messes_ref.get() or {}

    user_mess_list = []
    for mid, mdata in (all_messes.items() if isinstance(all_messes, dict) else []):
        members = mdata.get("Members", {}) or {}
        if name_key in members:
            total_meals = total_cash = total_expense = 0.0
            for mkey in members.keys():
                total_meals += float(mdata.get(f"{mid}_{mkey}_Meals", 0) or 0)
                total_cash += float(mdata.get(f"{mid}_{mkey}_Cash", 0) or 0)
                total_expense += float(mdata.get(f"{mid}_{mkey}_Expense", 0) or 0)
            meal_rate = (total_expense / total_meals) if total_meals else 0.0
            mess_balance = total_cash - total_expense

            members_list = []
            for mkey, mem in members.items():
                meals = float(mdata.get(f"{mid}_{mkey}_Meals", 0) or 0)
                cash = float(mdata.get(f"{mid}_{mkey}_Cash", 0) or 0)
                expense = float(mdata.get(f"{mid}_{mkey}_Expense", 0) or 0)
                individual_cost = meals * meal_rate
                balance = cash - individual_cost
                members_list.append({
                    "name": mem.get("name"),
                    "role": mem.get("role"),
                    "meals": meals,
                    "cash": cash,
                    "expense": expense,
                    "individual_cost": individual_cost,
                    "balance": balance,
                    "key": mkey
                })

            user_mess_list.append({
                "mess_id": mid,
                "totals": {
                    "meals": total_meals,
                    "cash": total_cash,
                    "expense": total_expense,
                    "meal_rate": meal_rate,
                    "balance": mess_balance
                },
                "members": members_list
            })

    # sort latest first (by id descending)
    user_mess_list = sorted(user_mess_list, key=lambda x: x["mess_id"], reverse=True)

    # optional: if ?mess_id=... show selected detail
    selected_id = request.GET.get("mess_id")
    selected = None
    if selected_id:
        for m in user_mess_list:
            if m["mess_id"] == selected_id:
                selected = m
                break

    context = {
        "username": name,
        "role": users_ref.child(name_key).get().get("role", "member"),
        "mess_list": user_mess_list,
        "selected_mess": selected,
    }
    return render(request, "view_mess.html", context)


# ---------------- LOGOUT & LEAVE ---------------- #
def logout_view(request):
    request.session.flush()
    return redirect("login")

def leave_mess_view(request):
    # disassociate user (keeps DB per-member fields intact)
    if "user" not in request.session or "name" not in request.session:
        return redirect("login")
    name = request.session["name"]
    name_key = name.replace(" ", "_").replace(".", "_")
    users_ref = db.reference("users")
    users_ref.child(name_key).update({"messId": None, "role": None, "serial": None})
    request.session.pop("mess_id", None)
    return redirect("dhokbabana")