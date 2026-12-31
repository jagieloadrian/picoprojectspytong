class ISSState:
    def __init__(self):
        self.located = False
        self.current_lat = 0.0
        self.current_lon = 0.0
        self.target_lat = 0.0
        self.target_lon = 0.0
        self.last_api_time = 0.0
