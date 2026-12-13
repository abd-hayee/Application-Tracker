from extractor import extract_opportunity


with open("eval/oxford_collapsed.txt") as file:
    text = file.read()

result = extract_opportunity(text)

print(result.name)
print(result.deadline)
print(result.deadline_time_zone)


for todo in result.todos:
    print(todo)
