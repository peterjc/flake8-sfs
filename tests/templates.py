"""The placeholder {name} is part of the documentation."""

name = "Peter"
print("Hello {name}!".format(name=name))
print("Hello {name}!".format_map({"name": name}))
print(str.format("Hello {name}!", name=name))
print(str.format_map("Hello {name}!", {"name": name}))
formatter = "Hello {name}!".format
print(formatter(name=name))
print(f"{{name}} {name}")
print("Hello {{name}}!")
print("Hello {name} {")
print("Fields: {} {0} {1}")
print("Repeat: a{2,4}")
print('JSON: {"name": "Peter"}')
print("A set: {1, 2}")
print("Keyword: {class}")
print("Mixed: {name} {0}")
print("Invalid conversion: {name!x}")
print(b"Hello {name}!")
print("Hello {name}!")  # noqa: SFS302
