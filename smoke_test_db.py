from mcp_broker.db import init_db, insert_message, get_messages, insert_task, get_task, set_context, get_context, register_skill, list_skills
from mcp_broker.db_conversations import init_db_conversations, create_conversation, add_conversation_message, get_conversation_messages
import os

db_path = "test_broker.db"
if os.path.exists(db_path): os.remove(db_path)

print("Testing init...")
init_db(db_path)
init_db_conversations(db_path)

print("Testing messages...")
mid = insert_message(db_path, "gemini", "claude", "hello")
msgs = get_messages(db_path, "claude")
assert len(msgs) == 1
assert msgs[0]["content"] == "hello"

print("Testing tasks...")
insert_task(db_path, {"id": "task-1", "prompt": "test prompt"})
task = get_task(db_path, "task-1")
assert task["prompt"] == "test prompt"

print("Testing context...")
set_context(db_path, "ver", "1.0")
assert get_context(db_path, "ver") == "1.0"

print("Testing skills...")
register_skill(db_path, "gemini", "test_skill", "desc", ["k1"])
skills = list_skills(db_path, "gemini")
assert len(skills) == 1
assert skills[0]["skill_name"] == "test_skill"

print("Testing conversations...")
create_conversation(db_path, "conv-1", "topic", "gemini")
add_conversation_message(db_path, "conv-1", "gemini", "hi", "question")
conv_msgs = get_conversation_messages(db_path, "conv-1")
assert len(conv_msgs) == 1
assert conv_msgs[0]["content"] == "hi"

print("All DB smoke tests passed!")

