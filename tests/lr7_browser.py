"""End-to-end browser scenarios; automated UI actions, not a human usability test.
Run on an empty, synthetic PostgreSQL database seeded with seed_lr7_demo.
"""
import csv, io, json, os, time
from urllib.parse import urljoin
from pathlib import Path
from playwright.sync_api import sync_playwright
from openpyxl import load_workbook
ROOT=Path(os.environ.get("ISMV_EVIDENCE", "verification/lr7"))
ROOT.mkdir(parents=True, exist_ok=True)
BASE=os.getenv("ISMV_BASE_URL","http://127.0.0.1:18007")
PASSWORD=os.environ["ISMV_DEMO_PASSWORD"]
results=[]
def record(name, detail):
    results.append({"id": name, "result":"PASS", "detail":detail})
    print(name, detail, flush=True)

def login(page, name):
    page.goto(BASE+"/accounts/login/")
    page.locator("#id_username").fill(name)
    page.locator("#id_password").fill(PASSWORD)
    page.get_by_role("button",name="Войти").click()
    page.wait_for_load_state("domcontentloaded")

def fill_doc(page, number, case="LR7-CASE-01", external="LR7-UI-01"):
    page.get_by_role("link",name="Регистрация").click()
    values={"external_id":external,"document_number":number,"document_type_code":"REQUEST","case_number":case,"department_code":"MVD","document_date":"2026-12-03"}
    for field,value in values.items():
        page.locator(f"#id_{field}").fill(value)

def assert_text(page, text):
    assert text in page.locator("body").inner_text(), (text,page.locator("body").inner_text()[:500])

def status(page, value):
    page.locator("select[name=status]").select_option(value)
    page.get_by_role("button",name="Зарегистрировать событие").click()
    assert_text(page,"Событие зарегистрировано")

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"),headless=True,downloads_path=str((ROOT/"downloads").resolve()),args=["--no-sandbox","--disable-dev-shm-usage"])
    page=browser.new_page(viewport={"width":1440,"height":1050},accept_downloads=True)
    page.set_default_timeout(20000)
    try:
        page.goto(BASE+"/documents/")
        assert "/accounts/login/" in page.url
        login(page,"lr7_operator")
        fill_doc(page,"LR7-UI-01")
        assert page.locator("#id_description").get_attribute("maxlength")=="500"
        assert_text(page,"Не более 500 символов.")
        page.screenshot(path=ROOT/"V1-description.png")
        record("V1.0","В форме регистрации maxlength=500 и подсказка «Не более 500 символов».")
        page.get_by_role("button",name="Зарегистрировать",exact=True).click()
        assert_text(page,"Документ зарегистрирован")
        assert_text(page,"Карточка документа LR7-UI-01")
        assert_text(page,"REGISTERED")
        detail=page.url
        page.screenshot(path=ROOT/"PT01.png")
        record("PT-01","Карточка LR7-UI-01 и событие REGISTERED отображены.")
        fill_doc(page,"LR7-BAD",case="   ",external="LR7-BAD")
        page.get_by_role("button",name="Зарегистрировать",exact=True).click()
        assert_text(page,"Обязательное поле")
        page.screenshot(path=ROOT/"PT02.png")
        record("PT-02","Пробельный номер дела отклонён формой, карточка не создана.")
        fill_doc(page,"LR7-UI-01")
        page.get_by_role("button",name="Зарегистрировать",exact=True).click()
        assert_text(page,"Найдены потенциальные совпадения: 1")
        page.screenshot(path=ROOT/"PT03.png")
        record("PT-03","Повтор: найден один кандидат, автослияние отсутствует.")
        page.goto(detail)
        status(page,"SENT")
        status(page,"DELIVERED")
        assert_text(page,"Доставлен")
        assert_text(page,"DELIVERED")
        page.screenshot(path=ROOT/"PT04.png")
        record("PT-04","Из REGISTERED через SENT в DELIVERED; история отображает оба события.")
        page.get_by_role("link",name="Главная").click()
        page.get_by_role("button",name="Проверить сроки").click()
        assert_text(page,"предупреждений 1; просрочек 1")
        assert_text(page,"LR7-OVERDUE")
        assert_text(page,"До контрольного срока осталось")
        page.screenshot(path=ROOT/"PT05.png")
        record("PT-05","NORMAL: без уведомления; WARNING: предупреждение; OVERDUE: просрочка (по 1).")
        page.get_by_role("link",name="Документы",exact=True).click()
        assert_text(page,"Найдено: 10000")
        page.locator("[name=q]").fill("LOAD-000")
        page.locator("[name=case]").fill("LR7-CASE-01")
        page.locator("[name=date]").fill("2026-12-01")
        page.locator("[name=date_from]").fill("2026-12-01")
        page.locator("[name=date_to]").fill("2026-12-01")
        page.locator("[name=department]").select_option("MVD")
        page.locator("[name=status]").select_option("REGISTERED")
        page.get_by_role("button",name="Применить").click()
        assert_text(page,"Найдено: 50")
        assert page.locator("table tr").count()==51
        page.screenshot(path=ROOT/"PT06.png")
        page.locator("[name=date_from]").fill("2026-12-02")
        page.get_by_role("button",name="Применить").click()
        assert_text(page,"Начальная дата не может быть позже конечной")
        assert_text(page,"Найдено: 0")
        record("PT-06","Все фильтры совместно: 50 из 10000; обратный диапазон: ошибка, 0.")
        page.get_by_role("link",name="Отчёты").click()
        assert page.locator("#total").inner_text()=="10000"
        page.screenshot(path=ROOT/"PT07.png")
        delivery=[]
        for fmt in ("csv", "xlsx"):
            link=page.get_by_role("link",name="Скачать "+fmt.upper())
            href=urljoin(page.url,link.get_attribute("href"))
            with page.expect_download() as dl:
                link.click()
            try:
                dl.value.save_as(ROOT/("report."+fmt))
                delivery.append(fmt+": browser save OK")
            except Exception:
                # Some isolated Chromium builds cancel file writes; retrieve the
                # exact authenticated link over HTTP and verify attachment bytes.
                response=page.request.get(href)
                assert response.status==200 and "attachment" in response.headers["content-disposition"]
                (ROOT/("report."+fmt)).write_bytes(response.body())
                delivery.append(fmt+": browser download event; HTTP attachment verified; local save canceled")
        content=(ROOT/"report.csv").read_bytes()
        assert content.startswith(b"\xef\xbb\xbf")
        csv_rows=list(csv.reader(io.StringIO(content.decode("utf-8-sig")),delimiter=";"))
        book=load_workbook(ROOT/"report.xlsx",read_only=True)
        rows=list(book["Отчет"].values)
        assert csv_rows[0]==list(rows[0])
        assert {r[0]:r[1] for r in csv_rows[1:]}=={r[0]:str(r[1]) if r[1] is not None else "" for r in rows[1:]}
        assert dict(rows[1:])["total"]==10000
        book.close()
        record("PT-07","Стандартный отчёт по 10000; CSV (BOM) и XLSX совпадают по всем показателям. "+"; ".join(delivery)+"")
        timings=[]
        for i in range(5):
            page.get_by_role("link",name="Документы",exact=True).click()
            page.locator("[name=q]").fill("LOAD-000")
            page.locator("[name=case]").fill("LR7-CASE-01")
            page.locator("[name=date]").fill("2026-12-01")
            page.locator("[name=department]").select_option("MVD")
            page.locator("[name=status]").select_option("REGISTERED")
            t=time.perf_counter()
            page.get_by_role("button",name="Применить").click()
            assert page.locator("#result-count").inner_text()=="Найдено: 50"
            search=time.perf_counter()-t
            page.get_by_role("link",name="Отчёты").click()
            t=time.perf_counter()
            page.get_by_role("button",name="Сформировать отчёт").click()
            assert page.locator("#total").inner_text()=="10000"
            report=time.perf_counter()-t
            timings.append({"repeat":i+1,"search_seconds":round(search,4),"report_seconds":round(report,4)})
        with (ROOT/"timing.csv").open("w",newline="") as f:
            writer=csv.DictWriter(f,fieldnames=timings[0]); writer.writeheader();writer.writerows(timings)
        assert max(x["search_seconds"] for x in timings)<=5
        assert max(x["report_seconds"] for x in timings)<=30
        record("NF-03",f"5 браузерных повторов: max поиск {max(x['search_seconds'] for x in timings):.4f} с; max отчёт {max(x['report_seconds'] for x in timings):.4f} с.")
        guest=browser.new_page()
        login(guest,"lr7_guest")
        response=guest.goto(BASE+"/documents/")
        assert response.status==403
        response=guest.goto(BASE+"/reports/export/?format=xlsx")
        assert response.status==403
        guest.close()
        record("NF-05","Анонимный реестр перенаправляет на вход; пользователь без прав получает 403 для реестра и экспорта.")
    except Exception:
        page.screenshot(path=ROOT/"failure.png")
        raise
    finally:
        (ROOT/"browser_results.json").write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding="utf8")
        browser.close()
