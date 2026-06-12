import asyncio
import websockets
import json
import random

rooms = {}  # room_code → list of connected websockets

# generate a random 4-character room code
def generate_room_code():
    code=""
    for i in range(4):
        code+=chr(random.randint(65,90))
    return code

# handle each connected client
async def handle_client(websocket):
    room_code = None
    try:
        async for message in websocket:
            data = json.loads(message)
            if data["type"] == "create_room":
                room_code = generate_room_code()
                rooms[room_code] = {"clients":[websocket],"public_keys":[]}
                await websocket.send(json.dumps({"type": "room_created", "code": room_code}))
            elif data["type"] == "join_room":
                if data["code"] in rooms and len(rooms[data["code"]]["clients"]) < 2:
                    room_code = data["code"]
                    rooms[room_code]["clients"].append(websocket)
                    await websocket.send(json.dumps({"type": "room_joined", "code": room_code}))
                else:
                    await websocket.send(json.dumps({"type": "error", "message": "Room full or doesn't exist"}))
            elif data["type"] == "public_key":
                rooms[room_code]["public_keys"].append(data["key"])
                if len(rooms[room_code]["public_keys"]) == 2:
                    for i in range(len(rooms[room_code]["clients"])):
                        await rooms[room_code]["clients"][i].send(json.dumps({"type": "public_key", "key": rooms[room_code]["public_keys"][1 - i]}))
            elif data["type"] == "message" :
                for client in rooms[room_code]["clients"]:
                    if client != websocket:
                        await client.send(json.dumps({"type": "message", "message": data["message"], "username": data["username"]}))
    finally:
        if room_code and room_code in rooms:
                for client in rooms[room_code]["clients"]:
                    if client != websocket:
                        try:
                            await client.send(json.dumps({"type": "error", "message": "Other person disconnected"}))
                        except:
                            pass
                del rooms[room_code]
# start the server
async def main():
    async with websockets.serve(handle_client, "localhost", 8765):
        await asyncio.Future()

asyncio.run(main())
