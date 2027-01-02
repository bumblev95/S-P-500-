# 공시 접수 시각 복구 경로 — 2026-12-08

**실제 SEC 자료 수집은 완료하지 못했다.** 현재 실행 환경에 유효한 `SEC_USER_AGENT` 연락처 설정이 없어 수집기는 HTTP 요청 전에 종료 코드 2로 중단했다. 실제 요청 0개, 신규 원문 0개, 새 접수 시각 0개다. 연락처를 추정하거나 임의 문자열로 설정하지 않았다.

## 구체화한 복구 작업

직전 cashflow-input-v1의 고정 238행과 원본 submissions 4개를 읽어, 정책 B에서 부족한 근거를 정확한 CIK/accession으로 묶었다. 165개 미확인 기업·날짜 행에는 고유한 **11개 CIK / 243개 누락 accession**이 연결된다. 하나의 행에 공시가 두 개 필요할 수 있어 accession 수와 행 수는 다르다. 이 수치는 예측 표본이나 새 성능이 아니다.

- `PLAN.json`: 고정 원 행/프로토콜 해시, 필요한 accession·filed·관련 origin, 최초 issuer별 submissions URL 11개.
- `scripts/recover_cashflow_clocks.py`: 현재 submissions를 먼저 확인하고, SEC가 열거한 역사 파일 중 필요한 filing-date 범위를 포함하는 페이지만 조회한다.
- 동일 CIK·accession의 날짜/시각 충돌, 다른 CIK, 잘못된 열 길이·시간대, 손상된 원문/압축 해시를 차단한다. filed 날짜로 접수 시각을 만들어 넣지 않는다.
- 신규 요청 최대 40개, 요청 간 0.55초 이상, 요청별 재시도 없음. 401/403/429 등 HTTP 오류에는 이후 모든 요청을 중단한다. 수집된 원문은 gzip과 raw/stored SHA-256, URL·조회 시각으로 보존하고 중단 뒤 재개할 수 있다. 연락처 값은 저장/출력하지 않는다.
- 네트워크 없는 재실행은 저장된 근거만 읽고 새 요청을 하지 않는다. 보강 시각을 원래 origin 이전의 원문 vintage 인증이나 새 예측 발행으로 취급하지 않는다.

## 검증과 실제 상태

**13개 테스트 통과**: 기존 현금흐름 경계 6개 + 새 복구 테스트 7개. 새 테스트는 정확한 시각/CIK/배열/충돌, issuer·날짜별 역사 페이지 제한, 설정 누락 시 요청 0회, HTTP 거절 시 요청 1회 뒤 중단, 오프라인 계획 재현, 모의 역사 페이지 수집→오프라인 재현→손상 해시 거절을 확인한다. 모의 이메일/HTTP 403/복구 성공은 전부 합성 테스트이며 실제 SEC 요청이나 데이터 복구가 아니다.

실제 수집 명령을 두 개의 별도 출력 디렉터리에서 실행했다. 두 번 모두 동일한 설정 누락으로 실제 요청 없이 중단했다. PLAN/status/joined-clocks 파일이 바이트 단위로 일치했다. 기존 접수 시각 대조 상태는 27개 확인/165개 누락으로 그대로다. 새 원문과 접수 시각을 얻었다고 보고하지 않는다.

- PLAN SHA-256: `ec2f05765c0a540407894bba25574729ef3dd99590e2d501f689bf53b21d68ce`
- 수집기 SHA-256: `3142e1a1a3c363c677497b322f1f0e61545974fd243bfdd076d78eab26672c40`
- `status.json`: 실제 실행 오류·요청 수·근거 확보 수·승격 없음.
- `joined-clocks.json`: 기존 192개 구성 행의 근거별 시각/누락을 전부 보존.

```bash
python scripts/recover_cashflow_clocks.py --output /tmp/cashflow-clocks --collect
python scripts/recover_cashflow_clocks.py --output /tmp/cashflow-clocks
python -m unittest discover -s scripts -p "test_cashflow*.py"
```

첫 명령은 유효한 기존 SEC 연락처 설정이 있는 실행 환경에서만 수집한다. 두 번째 명령은 네트워크 없이 저장 원문을 재검증한다. 파일이 없으면 복구 계획/기존 근거 상태만 생성한다.

## 연구 범위와 다음 단계

예측 성능 가설 0개·모델 학습 0개·선정/승격 0개다. MAPE/수익률 MAE/상승·하락 포착/확률·매매 성과를 새로 계산하지 않았다. 앞서 실패한 혼합·오차 보정 후보와 전체 결과를 유지했다. 새 SEC 원문 확보 뒤 정확한 accession/접수 시각을 연결하고 원 재무제표/정정 이력을 대조해야 한다. 그 다음 별도 사전등록으로 기업 현금흐름 변화와 시장 공통 충격의 예측 효과를 검토한다.

확인 main `7def93bf818696b7e9b5830edac4f194afede873`, 연구 parent `6fbea9af8218ed4b4953dc8104ac7d462512594f`. PR #25는 open/draft이며 병합되지 않았다. main에는 joint-indicator 기록이 없어 연구 branch를 이어간다. 별도 사전 발행 branch head `f3a4f642df2ffa236fad2d435bc3034b8f4f96f8`는 그대로이고 2/5 코호트다. 정확한 11월 23일 목표 archive는 확인 main에 여전히 없다. 두 번째 구간 목표 12월 28일은 아직 미래여서 전체 연구가 완전히 막힌 상태로 판단하지 않는다. 이 실행에서 그 구간의 신규 발행/관측/점수 또는 감사 재실행은 주장하지 않는다.

현재 UI·서비스 예측/순위·실전/모의운용 및 자동 승격 정책·기존 연구 기록을 변경하지 않았으며 PR 자동 병합도 하지 않는다.

근거: 2026-12-08 확인한 SEC 공식 API 문서는 recent 외 추가 역사 파일이 있을 수 있음을 설명한다. 이를 이용해 필요한 파일만 좁히는 복구 경로를 구현했다.
https://www.sec.gov/search-filings/edgar-application-programming-interfaces
