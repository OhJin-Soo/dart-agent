import csv
import os
from datetime import datetime
from dotenv import load_dotenv
import requests

load_dotenv()

ERROR_MESSAGES = {
"010": "등록되지 않은 키입니다.",
"011": "사용할 수 없는 키입니다. 오픈API에 등록되었으나, 일시적으로 사용 중지된 키를 통하여 검색하는 경우 발생합니다.",
"012": "접근할 수 없는 IP입니다.",
"013": "조회된 데이터가 없습니다.",
"014": "파일이 존재하지 않습니다.",
"020": "요청 제한을 초과하였습니다. 일반적으로는 20,000건 이상의 요청에 대하여 이 에러 메시지가 발생되나, 요청 제한이 다르게 설정된 경우에는 이에 준하여 발생됩니다.",
"021": "조회 가능한 회사 개수가 초과하였습니다.(최대 100건)",
"100": "필드의 부적절한 값입니다. 필드 설명에 없는 값을 사용한 경우에 발생하는 메시지입니다.",
"101": "부적절한 접근입니다.",
"800": "시스템 점검으로 인한 서비스가 중지 중입니다.",
"900": "정의되지 않은 오류가 발생하였습니다.",
"901": "사용자 계정의 개인정보 보유기간이 만료되어 사용할 수 없는 키입니다. 관리자 이메일(opendart@fss.or.kr)로 문의하시기 바랍니다.",
}

REPORT_CODES = {
    "A": "정기공시",
    "B": "주요사항보고",
    "C": "발행공시",
    "D": "지분공시",
    "E": "기타공시",
    "F": "외부감사관련",
    "G": "펀드공시",
    "H": "자산유동화",
    "I": "거래소공시",
    "J": "공정위공시",
}




def fetch_financial_statements(
    crtfc_key,
    corp_code=None,
    bgn_de=None,
    end_de=None,
    last_reprt_at=None,
    pblntf_ty=None,
    pblntf_detail_ty=None,
    corp_cls=None,
    sort_mth=None,
    page_no=None,
    page_count=None,
):
    url = "https://opendart.fss.or.kr/api/list.json"
    params = {
        "crtfc_key": crtfc_key or os.getenv("DART_API_KEY"),
    }

    optional_params = {
        "corp_code": corp_code,
        "bgn_de": bgn_de,
        "end_de": end_de,
        "last_reprt_at": last_reprt_at,
        "pblntf_ty": pblntf_ty,
        "pblntf_detail_ty": pblntf_detail_ty,
        "corp_cls": corp_cls,
        "sort_mth": sort_mth,
        "page_no": page_no,
        "page_count": page_count
    }

    params.update({k: v for k, v in optional_params.items() if v is not None})

    response = requests.get(url, params=params, timeout=30)
    if response.status_code != 200:
        raise Exception(f"Failed to fetch financial statements: {response.status_code}")

    data = response.json()
    status = data.get("status")
    message = data.get("message")
    if status != "000":
        error_desc = ERROR_MESSAGES.get(status, "Unknown error")
        if status == "013":
            print(f"[정보] {bgn_de} ~ {end_de} 기간 동안 공시된 재무제표가 없습니다.")
            return []
        raise Exception(f"[API 오류] 상태 코드: {status} - {error_desc}\n -> DART 응답 메시지: {message}")

    results = []
    for item in data.get("list", []):
        results.append(
            {
                "corp_code": item.get("corp_code"),
                "corp_name": item.get("corp_name"),
                "stock_code": item.get("stock_code"),
                "corp_cls": item.get("corp_cls"),
                "report_nm": item.get("report_nm"),
                "report_ty": item.get("report_ty"),
                "report_dt": item.get("report_dt"),
                "report_time": item.get("report_time"),
            }
        )
    return results


def fetch_all_reports_last_n_years(crtfc_key=None):
    current_year = datetime.now().year
    years = [str(current_year - 1), str(current_year)]
    all_data = []
    api_key = crtfc_key or os.getenv("DART_API_KEY")

    if not api_key:
        raise ValueError("DART API key가 없습니다. .env 또는 인자로 crtfc_key를 제공하세요.")

    quarter_ranges = [
        ("0101", "0331"),
        ("0401", "0630"),
        ("0701", "0930"),
        ("1001", "1231"),
    ]

    for year in years:
        for code, code_name in REPORT_CODES.items():
            for start_mmdd, end_mmdd in quarter_ranges:
                bgn_de = f"{year}{start_mmdd}"
                end_de = f"{year}{end_mmdd}"
                print(f"수집 중: {year}년 {code_name} ({bgn_de}~{end_de})")
                try:
                    result = fetch_financial_statements(
                        api_key,
                        bgn_de=bgn_de,
                        end_de=end_de,
                        pblntf_ty=code,
                    )
                    all_data.extend(result)
                except Exception as e:
                    print(f"수집 중 오류 발생: {e}")
                    continue
    return all_data

def save_to_csv(all_data, filename):
    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["corp_code", "corp_name", "stock_code", "corp_cls", "report_nm", "report_ty", "report_dt", "report_time"])
        for i in all_data:
            writer.writerow([i["corp_code"], i["corp_name"], i["stock_code"], i["corp_cls"], i["report_nm"], i["report_ty"], i["report_dt"], i["report_time"]])

def main():
    all_data = fetch_all_reports_last_n_years()
    #print(all_data)
    save_to_csv(all_data, "all_data.csv")

if __name__ == "__main__":
    main()