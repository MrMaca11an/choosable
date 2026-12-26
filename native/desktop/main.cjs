const {app,BrowserWindow,shell}=require('electron');
const cfg=require('./settings.json');
const url=process.env.CHOOSABLE_URL||cfg.url;
if(!/^https:\/\//.test(url)&&!/^http:\/\/127\.0\.0\.1:\d+$/.test(url))throw Error('Configure a trusted HTTPS Choosable URL in settings.json');
const origin=new URL(url).origin;
function create(){const win=new BrowserWindow({width:1200,height:860,minWidth:360,minHeight:600,title:'Choosable',backgroundColor:'#f7f4ed',webPreferences:{nodeIntegration:false,contextIsolation:true,sandbox:true}});win.webContents.on('will-navigate',(event,to)=>{if(new URL(to).origin!==origin){event.preventDefault();if(/^https:\/\//.test(to))shell.openExternal(to)}});win.webContents.setWindowOpenHandler(({url:to})=>{if(/^https:\/\//.test(to))shell.openExternal(to);return {action:'deny'}});win.webContents.session.setPermissionRequestHandler((_w,_p,cb)=>cb(false));win.loadURL(url)}
app.whenReady().then(()=>{create();app.on('activate',()=>{if(!BrowserWindow.getAllWindows().length)create()})});app.on('window-all-closed',()=>{if(process.platform!=='darwin')app.quit()});
