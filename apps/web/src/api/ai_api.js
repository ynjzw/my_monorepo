
import request from '../util/request'

const chat_url='/chat'
export function chat(data){
    return request.post(
        chat_url,
        data
    )    
}

const synthesize_url='/routes/ai_api/synthesize/'
export function synthesize(text){
    return request.post(
        synthesize_url,
        { text, mode: 'sync' },
        { responseType: 'blob', timeout: 60000 }
    )
}

const speechtotext_url='/speechtotext'
export function speechtotext(){
    return request({
        url:speechtotext_url,
        method:'get'
    })    
}

const extract_triples_url='/extract_triples'
export function extract_triples(text){
    return request.post(
        extract_triples_url,
        text
    )    
}