import secrets
import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from app.config import ROOT
from app.graph import workflow, finish, pending
from app.services.safety import allowed
import logging
from fastapi import HTTPException
from pydantic import BaseModel, Field, StrictBool
from app.services.memory import clients
from app.services.memory import recall
from langgraph.types import Command


sessions = set()
locks = {}

def session(request):
    
    sid = request.cookies.get('travel_session')
    if sid not in sessions:
        raise HTTPException(401, 'Reload the application to start a session.')
    return sid



class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000)
    compare: bool = False

class ApprovalRequest(BaseModel):
    approved: StrictBool
    approval_id: str



@asynccontextmanager
async def lifespan(app: FastAPI):
    await asyncio.to_thread(clients)
    yield


app = FastAPI(title='Travel Support AI', lifespan=lifespan)
app.mount('/static', StaticFiles(directory=ROOT / 'app/static'), name='static')
templates = Jinja2Templates(directory=ROOT / 'app/templates')



@app.get('/')
def home(request: Request):
    response = templates.TemplateResponse(request=request, name='index.html')
    if request.cookies.get('travel_session') not in sessions:
        sid = secrets.token_urlsafe(32)
        sessions.add(sid)
        response.set_cookie('travel_session', sid, httponly=True, samesite='strict')
    return response



@app.post('/api/chat')
async def chat(body: ChatRequest, request: Request):
    sid = session(request)
    async with locks.setdefault(sid, asyncio.Lock()):
        if sid in pending:
            raise HTTPException(409,'Resolve pending approval first.')
        try:
            q = body.question.strip()
            if not q or not await allowed([{'role':'user','content':q}]):
                return {'answer':'Request blocked by safety policy.', 'route':'guardrails'}
            
            history = await asyncio.to_thread(recall,sid,q)
            state = {'question':q,'compare':body.compare,'memory':history,'results':[],'context':'','query':'','error':'','comparison':{},'usage':{},'answer':''}
            result = await asyncio.to_thread(workflow().invoke,state,{'configurable':{'thread_id':sid}})
            return await finish(result,sid,q)
        except Exception:
            logging.exception('Chat failed')
            raise HTTPException(502,'Agent, safety or memory service unavailable. Check server logs.')



@app.post('/api/approve')
async def approve(body: ApprovalRequest, request: Request):
    sid = session(request)
    async with locks.setdefault(sid, asyncio.Lock()):
        if sid not in pending or pending[sid][0] != body.approval_id:
            raise HTTPException(409,'No matching pending approval.')
        _, q = pending[sid]
        try:
            result = await asyncio.to_thread(workflow().invoke,Command(resume=body.approved),{'configurable':{'thread_id':sid}})
            pending.pop(sid,None)
            return await finish(result,sid,q)
        except Exception:
            logging.exception('Approval failed')
            raise HTTPException(502,'Approval workflow failed. Check server logs.')