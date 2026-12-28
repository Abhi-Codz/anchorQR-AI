def generate_recommendation(risk):

    if risk == "HIGH":

        return (
            "Avoid opening this destination. "
            "The current checks found multiple risk indicators."
        )

    if risk == "MEDIUM":

        return (
            "Review the flagged indicators before opening this destination."
        )

    return (
        "No configured indicators were found. This does not establish that the destination is safe."
    )
