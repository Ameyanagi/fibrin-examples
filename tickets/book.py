import tickets

try:
    tickets.count(-3)
except tickets.InputError as error:
    print(error)
    print(error.code)
