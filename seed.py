import os
from sqlalchemy import text
from extensions import db
from models.product import Product
from models.category import Category

def _norm_name(s):
    return " ".join(s.strip().lower().split())

def find_image(upload_dir, filename):
    target = _norm_name(filename)
    for root, _, files in os.walk(upload_dir):
        for file in files:
            if _norm_name(file) == target:
                return os.path.relpath(os.path.join(root, file), upload_dir).replace("\\", "/")
    return "no-image.png"

def seed_complete_menu():
    print("=" * 60)
    print(" Pick'n Bite Cafe POS - Hard Product Seeder ")
    print("=" * 60)
    try:
        print("Wiping old records...")
        Product.query.delete()
        Category.query.delete()
        db.session.commit()
        try:
            db.session.execute(text("VACUUM"))
            db.session.commit()
        except Exception:
            db.session.rollback()
        print("✓ Old products and categories permanently removed.\n")

        menu_items = [
            # COMBO MEALS (5)
            {"name": "Burger Steak", "price": 55.00, "image": "Burger Steak.png", "category": "Combo Meals"},
            {"name": "Combo Meal (Burger with Fries)", "price": 75.00, "image": "Combo Meal (Burger with Fries).png", "category": "Combo Meals"},
            {"name": "Combo Meal (Burger with Milk Tea)", "price": 95.00, "image": "Combo Meal (Burger with Milk Tea).png", "category": "Combo Meals"},
            {"name": "Combo Meal (Burger with Milk Tea & Fries)", "price": 128.00, "image": "Combo Meal (Burger with Milk Tea & Fries).png", "category": "Combo Meals"},
            {"name": "Grilled Chicken Ala Soy (with 2 cups rice + Lemon Iced Tea)", "price": 159.00, "image": "Grilled Chicken Ala Soy (with 2 cups rice + lemon iced tea).png", "category": "Combo Meals"},
            
            # SILOG DISHES (14)
            {"name": "Siomai Rice", "price": 49.00, "image": "Siomai Rice.png", "category": "Silog Dishes"},
            {"name": "Cornsilog", "price": 79.00, "image": "Cornsilog.png", "category": "Silog Dishes"},
            {"name": "Hamsilog", "price": 79.00, "image": "Hamsilog.png", "category": "Silog Dishes"},
            {"name": "Hotsilog", "price": 79.00, "image": "Hotsilog.png", "category": "Silog Dishes"},
            {"name": "Longsilog", "price": 85.00, "image": "Longsilog.png", "category": "Silog Dishes"},
            {"name": "Lumpsilog", "price": 79.00, "image": "Lumpsilog.png", "category": "Silog Dishes"},
            {"name": "Bangsilog", "price": 85.00, "image": "Bangsilog.png", "category": "Silog Dishes"},
            {"name": "Baconsilog", "price": 95.00, "image": "Baconsilog.png", "category": "Silog Dishes"},
            {"name": "Chicksilog", "price": 89.00, "image": "Chicksilog.png", "category": "Silog Dishes"},
            {"name": "Tocilog", "price": 85.00, "image": "Tocilog.png", "category": "Silog Dishes"},
            {"name": "Tapsilog", "price": 85.00, "image": "Tapsilog.png", "category": "Silog Dishes"},
            {"name": "Pork Barbecue with Rice", "price": 99.00, "image": "Pork Barbecue with Rice.jpg", "category": "Silog Dishes"},
            {"name": "Pork / Chicken Sisig or Tuna Combo (w/ 2 cups rice)", "price": 99.00, "image": "Pork Chicken Sisig or Tuna Combo (w 2 cups rice).png", "category": "Silog Dishes"},
            {"name": "Tuna Kilawin (w/ Rice)", "price": 109.00, "image": "Tuna Kilawin (with rice).png", "category": "Silog Dishes"},
            
            # PASTA & SNACKS (7)
            {"name": "Small Fries", "price": 35.00, "image": "French Fries(Small).png", "category": "Pasta & Snacks"},
            {"name": "Medium Fries", "price": 65.00, "image": "French Fries(Medium).png", "category": "Pasta & Snacks"},
            {"name": "Large Fries", "price": 110.00, "image": "French Fries(Large).png", "category": "Pasta & Snacks"},
            {"name": "Siomai (5pcs)", "price": 40.00, "image": "Siomai (5pcs).png", "category": "Pasta & Snacks"},
            {"name": "Spaghetti", "price": 50.00, "image": "Spaghetti.png", "category": "Pasta & Snacks"},
            {"name": "Creamy Chicken Pasta", "price": 65.00, "image": "Creamy Chicken Pasta.png", "category": "Pasta & Snacks"},
            {"name": "Special Lomi", "price": 85.00, "image": "Special Lomi.png", "category": "Pasta & Snacks"},
            
            # DESSERTS (2)
            {"name": "Mais Con Yelo", "price": 50.00, "image": "Mais Con Yelo.png", "category": "Desserts"},
            {"name": "Halo-Halo", "price": 65.00, "image": "Halo-Halo.png", "category": "Desserts"},
            
            # BURGERS (1)
            {"name": "Soy Supreme Beef Burger", "price": 75.00, "image": "Soy Supreme Beef Burger.png", "category": "Burgers"},
            
            # MILK TEA (20)
            {"name": "Okinawa (Small)", "price": 55.00, "image": "Okinawa (Small).png", "category": "Milk Tea"},
            {"name": "Okinawa (Large)", "price": 75.00, "image": "Okinawa (Large).png", "category": "Milk Tea"},
            {"name": "Dark Chocolate (Small)", "price": 55.00, "image": "Dark Chocolate (Small).png", "category": "Milk Tea"},
            {"name": "Dark Chocolate (Large)", "price": 75.00, "image": "Dark Chocolate (Large).png", "category": "Milk Tea"},
            {"name": "Choco Hazelnut (Small)", "price": 55.00, "image": "Choco Hazelnut (Small).png", "category": "Milk Tea"},
            {"name": "Choco Hazelnut (Large)", "price": 75.00, "image": "Choco Hazelnut (Large).png", "category": "Milk Tea"},
            {"name": "Black Forest (Small)", "price": 55.00, "image": "Black Forest (Small).png", "category": "Milk Tea"},
            {"name": "Black Forest (Large)", "price": 75.00, "image": "Black Forest (Large).png", "category": "Milk Tea"},
            {"name": "Red Velvet (Small)", "price": 55.00, "image": "Red Velvet (Small).png", "category": "Milk Tea"},
            {"name": "Red Velvet (Large)", "price": 75.00, "image": "Red Velvet (Large).png", "category": "Milk Tea"},
            {"name": "Wintermelon (Small)", "price": 55.00, "image": "Wintermelon (Small).png", "category": "Milk Tea"},
            {"name": "Wintermelon (Large)", "price": 75.00, "image": "Wintermelon (Large).png", "category": "Milk Tea"},
            {"name": "Cookies & Cream (Small)", "price": 55.00, "image": "Cookies & Cream (Small).png", "category": "Milk Tea"},
            {"name": "Cookies & Cream (Large)", "price": 75.00, "image": "Cookies & Cream (Large).png", "category": "Milk Tea"},
            {"name": "Matcha (Small)", "price": 55.00, "image": "Matcha (Small).png", "category": "Milk Tea"},
            {"name": "Matcha (Large)", "price": 75.00, "image": "Matcha (Large).png", "category": "Milk Tea"},
            {"name": "Mango Cheesecake (Small)", "price": 55.00, "image": "Mango Cheesecake (Small).png", "category": "Milk Tea"},
            {"name": "Mango Cheesecake (Large)", "price": 75.00, "image": "Mango Cheesecake (Large).png", "category": "Milk Tea"},
            {"name": "Taro (Small)", "price": 55.00, "image": "Taro (Small).png", "category": "Milk Tea"},
            {"name": "Taro (Large)", "price": 75.00, "image": "Taro (Large).png", "category": "Milk Tea"},
            
            # SODA DRINKS (10)
            {"name": "Strawberry Soda (Small)", "price": 39.00, "image": "Strawberry Soda (Small).png", "category": "Soda Drinks"},
            {"name": "Strawberry Soda (Large)", "price": 55.00, "image": "Strawberry Soda (Large).png", "category": "Soda Drinks"},
            {"name": "Blueberry Soda (Small)", "price": 39.00, "image": "Blueberry Soda (Small).png", "category": "Soda Drinks"},
            {"name": "Blueberry Soda (Large)", "price": 55.00, "image": "Blueberry Soda (Large).png", "category": "Soda Drinks"},
            {"name": "Lychee Soda (Small)", "price": 39.00, "image": "Lychee Soda (Small).png", "category": "Soda Drinks"},
            {"name": "Lychee Soda (Large)", "price": 55.00, "image": "Lychee Soda (Large).png", "category": "Soda Drinks"},
            {"name": "Green Apple Soda (Small)", "price": 39.00, "image": "Green Apple Soda (Small).png", "category": "Soda Drinks"},
            {"name": "Green Apple Soda (Large)", "price": 55.00, "image": "Green Apple Soda (Large).png", "category": "Soda Drinks"},
            {"name": "Blue Lemonade Soda (Small)", "price": 39.00, "image": "Blue Lemonade Soda (Small).png", "category": "Soda Drinks"},
            {"name": "Blue Lemonade Soda (Large)", "price": 55.00, "image": "Blue Lemonade Soda (Large).png", "category": "Soda Drinks"},
        ]

        from flask import current_app
        upload_dir = os.path.join(current_app.static_folder, "uploads")
        found, missing = 0, 0
        category_cache = {}

        for index, item in enumerate(menu_items, start=1):
            image_path = find_image(upload_dir, item["image"])
            if image_path == "no-image.png":
                missing += 1
            else:
                found += 1

            cat_name = item["category"]
            if cat_name not in category_cache:
                category = Category.query.filter_by(name=cat_name).first()
                if category is None:
                    category = Category(name=cat_name)
                    db.session.add(category)
                    db.session.flush()
                category_cache[cat_name] = category
            else:
                category = category_cache[cat_name]

            product = Product(
                barcode=f"PB-{2000 + index}",
                name=item["name"],
                category=category,
                description=f"Freshly prepared {item['name']}.",
                price=item["price"],
                stock=100,
                image=image_path,
                is_available=True,
            )
            db.session.add(product)

        db.session.commit()
        print("=" * 60)
        print("SEEDING COMPLETE SUCCESS")
        print(f"Products Inserted : {Product.query.count()}")
        print(f"Categories Inserted : {Category.query.count()}")
        print("=" * 60)
    except Exception as e:
        db.session.rollback()
        print("\nERROR:", e)
        raise e

if __name__ == "__main__":
    from app import app
    with app.app_context():
        seed_complete_menu()