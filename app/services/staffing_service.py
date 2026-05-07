class StaffingService:

    # stations and what fraction of waiters go there
    STATION_SPLIT = {
        "main_floor": 0.40,
        "bar":        0.20,
        "patio":      0.25,
        "private":    0.15,
    }

    def calculate_staff(self, predicted_customers: int) -> dict:
        waiters  = max(1, predicted_customers // 20)
        chefs    = max(1, predicted_customers // 30)
        cleaners = max(1, predicted_customers // 50)

        # split waiters across stations
        by_station = {}
        assigned = 0
        stations = list(self.STATION_SPLIT.items())
        for i, (station, ratio) in enumerate(stations):
            if i == len(stations) - 1:
                # last station gets whatever is left so nothing is lost
                by_station[station] = max(0, waiters - assigned)
            else:
                count = max(0, round(waiters * ratio))
                by_station[station] = count
                assigned += count

        return {
            "total_staff": waiters + chefs + cleaners,
            "by_role": {
                "waiters":  waiters,
                "chefs":    chefs,
                "cleaners": cleaners,
            },
            "waiters_by_station": by_station,
        }

    def calculate_hourly_staff(self, hourly_covers: dict) -> dict:
        """
        Given {hour: covers} from ForecastingService.predict_hourly(),
        return {hour: staff_breakdown} so managers see who to call in when.
        """
        result = {}
        for hour, covers in hourly_covers.items():
            if covers == 0:
                continue
            result[hour] = self.calculate_staff(covers)
        return result