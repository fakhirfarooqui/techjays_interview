class InventoryService:

    def calculate_order_quantity(
        self,
        predicted_customers: int,
        avg_consumption: float,      # units per customer
        current_stock: float,
        safety_stock: float,
        shelf_life_days: int = 7,    # how many days before it spoils
        lead_time_days: int  = 1,    # days until supplier delivers
    ) -> dict:

        # how many days we can actually plan for before items expire
        planning_days = min(shelf_life_days, lead_time_days + shelf_life_days)

        daily_need   = predicted_customers * avg_consumption
        total_needed = daily_need * planning_days + safety_stock

        # never order more than we can use before it spoils
        max_usable   = daily_need * shelf_life_days
        capped_need  = min(total_needed, max_usable)

        order_qty    = max(0.0, round(capped_need - current_stock, 2))

        return {
            "order_quantity":  order_qty,
            "daily_need":      round(daily_need, 2),
            "planning_days":   planning_days,
            "max_usable":      round(max_usable, 2),
            "current_stock":   current_stock,
        }