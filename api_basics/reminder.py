import anthropic

client = anthropic.Anthropic()
model = "claude-sonnet-5-5"

def append_user_message(messages, text):
    user_message = {"role": "user", "content":text}
    messages.append(user_message)


def append_assistant_message(messages, text):
    assistant_message = {"role": "assistant", "content":text}
    messages.append(assistant_message)

def chat(messages):
    message = client.messages.create(
        model = model,
        max_tokens = 1000,
        messages=messages
    )
    for response in message.content:
        if response.type == "text":
            return response.text

def main():
    messages = []
    append_user_message(messages, "In 1 sentence, describe the biggest invention in the 20th century")
    answer = chat(messages)
    print(answer)
    append_assistant_message(messages, answer)
    append_user_message(messages, "What are 3 other major inventions in the same time period?")
    answer = chat(messages)
    print(answer)
    append_assistant_message(messages, answer)

main()