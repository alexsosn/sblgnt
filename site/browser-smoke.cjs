const {chromium,firefox}=require("playwright");
const assert=require("node:assert/strict");
(async()=>{
 for(const engine of [chromium,firefox]){
 const browser=await engine.launch({headless:true});
 try{
 const page=await browser.newPage({viewport:{width:390,height:844}});
 const errors=[],requests=[];
 page.on("pageerror",e=>errors.push(e.message));
 page.on("request",r=>requests.push(r.url()));
 await page.goto("http://127.0.0.1:8000/#lexicon");
 await page.locator("#lex-query").fill("λόγος");
 await page.locator("#lex-form button[type=submit]").click();
 await page.locator("#lex-results button").first().waitFor();
 assert.equal(requests.filter(u=>u.includes("/contexts/")).length,0);
 assert.equal(requests.filter(u=>u.includes("/entries/")).length,0);
 await page.locator("#lex-results button").first().click();
 await page.locator(".lex-definition").waitFor();
 assert.equal(await page.locator("#lex-heading").textContent(),"λόγος");
 assert.ok(await page.locator("#lex-gloss").textContent());
 await page.locator('[data-lex-tab="forms"]').click();
 assert.ok(await page.locator("#lex-content li").count()>1);
 await page.locator('[data-lex-tab="concordance"]').click();
 await page.locator("#lex-content mark").first().waitFor();
 assert.equal(await page.locator("#lex-content mark").count(),30);
 await page.locator("#lex-context-more").click();
 assert.equal(await page.locator("#lex-content mark").count(),60);
 assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),"mobile horizontal overflow");
 const url=page.url();
 await page.goto(url);
 await page.locator(".lex-definition").waitFor();
 assert.equal(await page.locator("#lex-heading").textContent(),"λόγος");
 await page.locator("#lex-field").selectOption("form");
 await page.locator("#lex-query").fill("λόγου");
 await page.locator("#lex-form button[type=submit]").click();
 await page.waitForFunction(()=>document.querySelector("#lex-status").textContent.includes("lexical entries")&&new URL(location.href).searchParams.get("lex-q")==="λόγου");
 assert.ok((await page.locator("#lex-results").textContent()).includes("λόγος"));
 await page.goto("http://127.0.0.1:8000/?m-lemma="+encodeURIComponent("λόγος")+"&m-case=genitive#morphology");
 await page.locator(".morph-token.match").first().click({timeout:60000});
 await page.locator("#morph-detail a").click();
 await page.locator(".lex-definition").waitFor();
 assert.equal(await page.locator("#lex-heading").textContent(),"λόγος");
 assert.deepEqual(errors,[]);
 console.log(engine.name()+": mobile dictionary, forms, concordance, deep link and morphology navigation passed");
 }finally{await browser.close();}
 }
})().catch(e=>{console.error(e);process.exit(1)});
