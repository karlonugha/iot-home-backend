from hypothesis import settings

settings.register_profile("default", max_examples=20)
settings.register_profile("ci", max_examples=100)
settings.load_profile("default")
