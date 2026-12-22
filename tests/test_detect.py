import detect


def test_flat_data_is_not_an_anomaly():
   assert detect.check_point([50, 50, 51, 49, 50], 50) is None


def test_big_jump_is_an_anomaly():
   hit = detect.check_point([50, 51, 49, 50, 50, 51, 49, 50], 95)
   assert hit is not None
   assert hit["z"] > 0


def test_small_jump_is_ignored():
   # far in standard deviations but under min_jump
   assert detect.check_point([50, 50, 50, 50, 50], 55) is None
