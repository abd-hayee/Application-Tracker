# AI assistance: I used Claude (Anthropic) as a tutor; it explained concepts and
# reviewed my code. This script runs the extractor on a saved sample page for testing.


from extractor import extract_opportunity


with open("eval/oxford_expanded.txt") as file:
    text = file.read()

result = extract_opportunity(text)

print(result.name)
print(result.deadline)
print(result.deadline_time_zone)


for todo in result.todos:
    print(todo)
