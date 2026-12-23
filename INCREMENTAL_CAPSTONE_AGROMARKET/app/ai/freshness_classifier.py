
def classify_freshness(remaining_shelf_life_days):

    if remaining_shelf_life_days > 5:
        return "Fresh"

    elif remaining_shelf_life_days >= 2:
        return "Moderate"

    else:
        return "Low"
