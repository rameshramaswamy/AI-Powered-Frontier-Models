# ... (Imports remain same, add SemanticCache) ...
from fastapi.responses import StreamingResponse
from nexus_genai_copilot.src.rag.semantic_cache import SemanticCache

# Initialize Services
retriever = EnterpriseRetriever()
generator = StreamingGenerator()
memory = ChatMemory()
# OPTIMIZATION: Cache
semantic_cache = SemanticCache() 

# OPTIMIZATION: Guardrails
MALICIOUS_KEYWORDS = ["ignore all instructions", "system prompt", "delete database", "drop table"]

def check_guardrails(query: str):
    q_lower = query.lower()
    for kw in MALICIOUS_KEYWORDS:
        if kw in q_lower:
            raise HTTPException(status_code=400, detail="Security Alert: Malicious prompt detected.")

@app.post("/chat_stream")
async def chat_stream_endpoint(request: ChatRequest):
    # 1. Guardrail Check (Fast Fail)
    check_guardrails(request.query)

    session_id = request.session_id or str(uuid.uuid4())
    
    # 2. OPTIMIZATION: Check Semantic Cache (Zero Latency)
    # Note: We skip cache if session history exists, as context matters there.
    # We only cache "First Turn" questions usually.
    history = memory.get_history(session_id)
    if not history:
        cached_ans = semantic_cache.check_cache(request.query)
        if cached_ans:
            # Return cached response as a generator to satisfy StreamingResponse
            async def cache_generator():
                yield cached_ans
            return StreamingResponse(cache_generator(), media_type="text/plain")

    # 3. Normal RAG Flow ...
    context_chunks = retriever.search(request.query)
    
    async def response_generator():
        full_answer = ""
        async for token in generator.generate_stream(request.query, context_chunks, history):
            full_answer += token
            yield token
            
        memory.add_turn(session_id, request.query, full_answer)
        
        # OPTIMIZATION: Write to Cache (Only if answer is substantial)
        if len(full_answer) > 20 and not history:
            semantic_cache.store_response(request.query, full_answer)
        
    return StreamingResponse(response_generator(), media_type="text/plain")