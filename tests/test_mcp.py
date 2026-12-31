from pathlib import Path
from importlib.util import find_spec
import tempfile
import json
import sys
import unittest
from planfirst.docs import build_index
from planfirst.server import create_server

@unittest.skipUnless(find_spec('mcp'),"Install the mcp extra to run transport tests")
class TransportTests(unittest.IsolatedAsyncioTestCase):
    async def test_default_denies_project_and_docs(self):
        server=create_server()
        self.assertEqual({t.name for t in await server.list_tools()},
                         {"research_plan","local_reference","linux_manual","diagnose_error","design_brief"})
        with self.assertRaises(ValueError):
            create_server(Path('/'))
        with self.assertRaises(ValueError):
            create_server(recall=True)
        with self.assertRaises(ValueError):
            create_server(local_only=True)

    async def test_stdio(self):
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)/'repo'
            root.mkdir()
            (root/'pyproject.toml').write_text('[tool.pytest.ini_options]')
            state=Path(folder)/'state'
            db=root/'guide.db'
            (root/'docs.txt').write_text("Sample systemd evidence")
            (root/'menu.py').write_text("other = 1\nmenu_item = 'Saved'\nlast = 2")
            build_index(root,db)
            examples=Path(__file__).resolve().parents[1]/'examples'
            params=StdioServerParameters(command=sys.executable,args=[
                '-m','planfirst','mcp','--root',str(root),'--db',str(db),'--state-dir',str(state),
                '--memory','--models',str(examples/'models.json'),'--local-only',
                '--usage-file',str(examples/'usage-demo.csv')])
            async with stdio_client(params) as (reader,writer):
                async with ClientSession(reader,writer) as session:
                    await session.initialize()
                    tools=(await session.list_tools()).tools
                    self.assertEqual(len(tools),13)
                    for tool in tools:
                        self.assertEqual(tool.annotations.readOnlyHint,tool.name not in (
                            'project_analysis','research_plan','retry_guard','save_project_note'))
                        self.assertNotIn("root",tool.inputSchema["properties"])
                        self.assertNotIn("state_dir",tool.inputSchema["properties"])
                        self.assertNotIn("db",tool.inputSchema["properties"])
                        self.assertNotIn("models",tool.inputSchema["properties"])
                        self.assertNotIn("usage_file",tool.inputSchema["properties"])
                    for name,config,expected in [
                        ("design_brief",{"modules":["web","game"]},"godot-saves"),
                        ("diagnose_error",{"error":"ENOSPC","facts":{"bytes_free":1024,"inodes_free":0}},"inode"),
                        ("save_project_note",{"kind":"test","note":"dns checks on staging"},"test"),
                        ("project_notes",{"query":"dns"},"staging"),
                        ("recommend_model",{"query":"code"},"example-local"),
                        ("recommend_model",{"query":"design"},'"model": null'),
                        ("token_report",{},"Sample data")]:
                        result=await session.call_tool(name,config)
                        self.assertFalse(result.isError,result)
                        self.assertIn(expected,result.content[0].text)
                    result=await session.call_tool('linux_manual',{'name':'df','ubuntu':'24.04'})
                    self.assertFalse(result.isError)
                    self.assertIn('/noble/man1/df.1.html',result.content[0].text)
                    for name,q,expected in [
                            ('project_excerpt','menu_item','Saved'),
                            ('documentation','systemd','evidence'),
                            ('research_plan','ubuntu dns','https://'),
                            ('local_reference','zzzzzzcustomxyz','No match.')]:
                        response=await session.call_tool(name,{'query':q})
                        self.assertFalse(response.isError,response)
                        self.assertEqual(len(response.content),1)
                        self.assertIn(expected,response.content[0].text)
                        if name=="research_plan":
                            self.assertIn("staging",response.content[0].text)

                    focused = await session.call_tool('project_excerpt', {'query':'menu_item','focus':True})
                    self.assertFalse(focused.isError)
                    self.assertEqual(focused.content[0].text, "menu.py:2: menu_item = 'Saved'")
                    analysis = await session.call_tool("project_analysis",{"lang":"en"})
                    self.assertIn("hits=1",analysis.content[0].text)
                    self.assertIn("pytest",analysis.content[0].text)
                    for blocked in [False,True]:
                        step = await session.call_tool("retry_guard",
                            {"action":"unit","event":"fail","error":"missing dependency"})
                        self.assertEqual(json.loads(step.content[0].text)["blocked"],blocked)
                    stopped = await session.call_tool("research_plan",{"query":"dns","action":"unit"})
                    self.assertIn("blocked=true",stopped.content[0].text)
                    self.assertNotIn("resolvectl",stopped.content[0].text)
                    resolved = await session.call_tool("retry_guard",{"action":"unit","event":"success"})
                    self.assertFalse(json.loads(resolved.content[0].text)["blocked"])
