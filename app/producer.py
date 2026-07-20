import json
import random
from threading import Thread, current_thread
import time
import re
import os
from openrouter import OpenRouter
from database.database import DataBase
from dto.events_dto import EventsDto, dataclass_to_json_schema
from database import database_interface
from dotenv import load_dotenv

load_dotenv()

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

def llm_gateway():
    schema_string = json.dumps(dataclass_to_json_schema(EventsDto))
    prompt = f"""
    Your role is to be a dummy data generator for my producer app.
    Generate a random human name and a random message simulating a feedback from the user/customer to the store.
    
    <JSON_SCHEMA>
    {schema_string}
    </JSON_SCHEMA>

    <COUNTRY_LIST>
    Brazil
    USA
    Canada
    Greece
    Ukrain
    Japan
    </COUNTRY_LIST>

    * You MUST return EXCLUSIVELY a valid JSON object matching the schema above.
    * No text before or after the JSON object.
    * The user/customer is not a tech person, it's just a regular person using a system or visiting a on sit store.
    * Mix good, bad and neutral feedbacks. Choice just one option of thoses.
    * Do NOT use markdown blocks like ```json.
    * The feedbacks should be mixed across any language and nationality. 
    * The names should be mixed across any language and nationality.
    * Sometimes add a very, very long message.
    """
    try:
        with OpenRouter(api_key=OPENROUTER_API_KEY) as openrouter:
            res = openrouter.chat.send(
                models=['poolside/laguna-m.1:free', 'nvidia/nemotron-3-ultra-550b-a55b:free', 'tencent/hy3:free'],
                messages=[{"role": "user", "content": prompt}],
                provider={"sort": "latency", "allow_fallbacks": True},
                stream=False
            )
        return res.choices[0].message.content
    except Exception as e:
        return str(e)

    
def producer() -> None:
    db = DataBase()
    pid= current_thread().name
    while True:
        random_msg_raw = llm_gateway().strip()
        try:
            random_msg = json.loads(random_msg_raw)
        except Exception as err:
            print(random_msg_raw, err)
            continue

        event = EventsDto(
            customer=random_msg.get('customer', 'Unknow customer'),
            long_text=random_msg.get('long_text', 'Unknow feedback')
        )
        try:
            db.insert(event)
        except Exception as err:
            err_msg = re.sub(r'\W+', '', str(err))
            print(err)
            return err_msg
        print(f'Message has been sent by thread {pid} -\n{event}!')
        time.sleep(random.random())

if __name__ == "__main__":
    NUM_WORKERS = 2
    threads = []
    for i in range(NUM_WORKERS):
        t = Thread(target=producer)
        t.start()
        threads.append(t)

    for t in threads:
        t.join()