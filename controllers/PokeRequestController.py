import json 
import logging

from fastapi import HTTPException
from models.PokeRequest import PokemonRequest
from utils.database import execute_query_json
from utils.AQueue import AQueue
from utils.ABlob import ABlob


# configurar el logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def select_pokemon_request( id: int ):
    try:
        query = "select * from pokequeue.requests where id = ?"
        params = (id,)
        result = await execute_query_json( query , params )
        result_dict = json.loads(result)
        return result_dict
    except Exception as e:
        logger.error( f"Error selecting report request {e}" )
        raise HTTPException( status_code=500 , detail="Internal Server Error" )


async def update_pokemon_request( pokemon_request: PokemonRequest) -> dict:
    try:
        query = " exec pokequeue.update_poke_request ?, ?, ?, ? "
        if not pokemon_request.url:
            pokemon_request.url = "";

        params = ( pokemon_request.id, pokemon_request.status, pokemon_request.url , pokemon_request.sample_size )
        result = await execute_query_json( query , params, True )
        result_dict = json.loads(result)
        return result_dict
    except Exception as e:
        logger.error( f"Error updating report request {e}" )
        raise HTTPException( status_code=500 , detail="Internal Server Error" )


async def insert_pokemon_request( pokemon_request: PokemonRequest) -> dict:
    try:
        #No deberia ejecutarse esto desde la cola?
        query = " exec pokequeue.create_poke_request ?, ? "
        params = ( pokemon_request.pokemon_type, pokemon_request.sample_size )
        result = await execute_query_json( query , params, True )
        result_dict = json.loads(result)

        logger.info(f"Insert request result: {result_dict}")
        await AQueue().insert_message_on_queue( result )
        logger.info(f"Inserteeed request result: {result_dict}")

        return result_dict
    except Exception as e:
        logger.error( f"Error inserting report reques {e}" )
        raise HTTPException( status_code=500 , detail="Internal Server Error" )

async def delete_pokemon_request( id: int ) -> dict:
    try:
        query = " exec pokequeue.delete_poke_request ? "
        params = (id,)
        result = await execute_query_json( query , params, True )
        result_dict = json.loads(result)

        if not result_dict:
            logger.info(f"No se encontró registro con id {id}")
            return {"message": "No record found with the given id."} 
    
        delete_message = [{"id": item["id"], "url": item["url"]} for item in result_dict]
        logger.info(f"Delete request message: {delete_message}")
        payload = json.dumps(delete_message)    
        logger.info(f"Delete request message sendiiing: {payload}")

        logger.info(f"Insert request result: {result_dict}")
        await AQueue().insert_message_on_queue( payload )
        logger.info(f"Inserteeed request result: {result_dict}")
        return result_dict
    except Exception as e:
        logger.error( f"Error deleting report request {e}" )
        raise HTTPException( status_code=500 , detail="Internal Server Error" )

async def get_all_request() -> dict:
    query = """
        select 
            r.id as ReportId
            , s.description as Status
            , r.type as PokemonType
            , r.url 
            , r.created 
            , r.updated
        from pokequeue.requests r 
        inner join pokequeue.statuses s 
        on r.id_status = s.id 
    """
    result = await execute_query_json( query  )
    result_dict = json.loads(result)
    blob = ABlob()
    for record in result_dict:
        id = record['ReportId']
        record['url'] = f"{record['url']}?{blob.generate_sas(id)}"
    return result_dict