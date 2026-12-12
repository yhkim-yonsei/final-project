# final-project

**격자 지도에서의 최단 경로 탐색 알고리즘 성능 비교**

상하좌우로 한 칸 이동할 때 비용이 1인 지도에서 BFS, 다익스트라, A*를 비교한다.
같은 입력을 세 방법에 전달하고, 최단 거리와 도달 여부가 일치하는지 확인한 뒤 실행 시간, 확장 정점 수와 최대 추적 메모리를 기록한다.

**결과를 바로 보려면** 압축을 풀고 `viewer.html`을 브라우저로 연다. 인터넷 연결이나 설치가 필요 없다.
크기, 벽 확률, 시드를 선택한다. 30 × 30, 20%에서 시드 0, 6, 5를 차례로 보면 각각 최단 거리 58, 우회 거리 60, 도착 불가 사례가 나온다. 화면의 경로 표시는 켜고 끌 수 있다. A* 동점 시 FIFO를 선택하면 추가 실험의 확장 영역을 볼 수 있다. 이 변형의 시간과 메모리는 측정하지 않았다.

## 1. 준비

Python 3.10 이상을 사용한다. 측정 환경은 CPython 3.12.16, Linux x86_64, AMD EPYC 7763이다. 모든 프로그램은 표준 라이브러리로 실행되며 별도 설치 항목은 없다. 압축을 푼 뒤 이 README가 있는 폴더에서 실행한다. Windows에서는 아래의 `python3`을 `py -3` 또는 `python`으로 바꿀 수 있다.

## 2. 제출된 측정값 검증

```bash
python3 -m unittest -v
python3 dataset.py
python3 analyze.py --verify
python3 cases.py
```

- 단위·통합 테스트 14개를 실행한다. 3 × 3 지도의 가능한 벽 배치 128개에서 모든 단순 경로를 열거해 얻은 거리와 비교한다. 오염된 중앙값과 지도 해시를 검출하는 테스트도 있다.
- 입력 파일 160건을 생성기 및 SHA-256 해시와 대조한다.
- 검증 명령은 모든 지도를 다시 생성하고 세 방법과 동점 규칙을 바꾼 A*를 재실행한다. 별도의 비트 연산으로 확인한 거리, 경로의 유효성, 확장 수와 시간 중앙값을 대조한다. 정상 출력에는 `PASS  160 maps | 480 results | 2400 timings`가 포함된다.
- 마지막 두 명령은 해당 데이터 폴더의 요약 CSV를 다시 만든다. 새로운 시간은 아래의 재측정 명령으로 얻는다.

## 3. 직접 실험하기

세 지도만 사용하는 빠른 점검은 다음 두 줄로 가능하다.

```bash
python3 experiment.py --quick --out quick
python3 analyze.py --data quick --verify
```

전체 실험은 다음 순서로 실행한다. 기기에 따라 수 분이 걸릴 수 있다. 기본 보고서 데이터인 `results/`와 구분해 새 파일은 `rerun/`에 기록한다.

```bash
python3 experiment.py --out rerun
python3 dataset.py --data rerun
python3 analyze.py --data rerun --verify
python3 cases.py --data rerun
python3 viewer.py --data rerun --out rerun/viewer.html
```

시간과 메모리는 시스템 상태, 파이썬 버전 및 실행 환경에 따라 변한다. 지도 해시, 도달 여부, 최단 거리, 확장 수를 먼저 비교한다. 원본의 입력 파일과 결과 화면은 다음 명령으로도 재생성할 수 있다.

```bash
python3 dataset.py --write
python3 viewer.py
```

## 4. 실험 조건

| 항목 | 설정 |
| --- | --- |
| 입력 | 한 변 30, 60, 120, 240 × 벽 생성 확률 0%, 10%, 20%, 30% × 시드 0~9 |
| 지도 | Python Random(seed)으로 행 우선 순서대로 각 칸에서 난수를 하나씩 생성한다. 난수가 설정 확률 미만이면 벽이다. 양 끝은 항상 개방한다. |
| 이동 | 왼쪽 위에서 오른쪽 아래로 이동한다. 이웃은 위, 아래, 왼쪽, 오른쪽 순서로 살핀다. 대각선 이동과 벽 통과를 금지한다. |
| 우선순위 | BFS는 deque, 다익스트라는 (g, 등록 순서), A*는 (g+h, h, 등록 순서)를 사용한다. h는 맨해튼 거리다. |
| 종료 | 유효한 목표 칸을 꺼낼 때 경로를 복원한다. 후보가 소진되면 경로 없음과 거리 -1을 반환한다. |
| 확장 수 | 실제 이웃을 검사한 칸 수다. 목표 칸과 힙의 오래된 항목을 제외한다. |
| 시간 | 지도 순서를 시드 2026으로 섞는다. 각 지도에서 세 방법을 한 번씩 예열한다. 실행 순서를 순환하며 perf_counter_ns로 5회씩 재고 중앙값을 구한다. 지도 생성과 검증은 제외하고 경로 복원은 포함한다. |
| 메모리 | 각 방법을 추가로 한 번씩 실행한다. 매번 gc.collect 후 tracemalloc을 시작해 해당 실행에서 추적한 최대 바이트 수를 구한다. 시간 측정 때는 추적하지 않는다. |

모든 조합을 포함하므로 160건 가운데 벽이 없는 지도는 크기별로 10번씩 같은 배치를 사용한다. 서로 다른 배치는 124개다. 도달 가능한 경우와 불가능한 경우를 분리해 집계한다. 결과 해석은 이 입력 범위와 구현에 한정한다.

## 5. 코드와 데이터 읽기

| 파일 | 용도 |
| --- | --- |
| `search.py` | 지도 생성, 이웃과 경로 복원, BFS, 다익스트라, A*, A* FIFO 변형 |
| `validation.py` | 행 경계 비트가 있는 비트 배열의 층별 확산으로 기준 거리 계산, 경로 검증 |
| `experiment.py` | 입력 순서, 예열과 반복, 시간·메모리 측정, 결과 기록 |
| `dataset.py`, `inputs/grids.txt` | 입력 생성과 검증. 각 지도의 첫 줄은 `> 크기 벽확률 시드` 형식이다. 다음 N줄의 점은 길, #은 벽이다. |
| `analyze.py`, `cases.py` | 결과 검증, 조건별 중앙값, 같은 지도끼리의 비율, 우회 사례와 시간 역전 분석 |
| `test_search.py`, `test_experiment.py` | 경로 탐색, 입력 생성, 측정과 집계 테스트 |
| `viewer.py`, `viewer_template.txt`, `viewer.html` | 탐색 이력을 다시 계산하고 독립 실행 가능한 HTML로 표시 |
| `results/environment.json` | 최초 측정 환경, 반복 횟수, 순서 시드 |
| `results/maps.csv` | 160건의 입력 매개변수, 순번, 실제 벽 수, 해시, 기준 거리, 추가 실험의 A* FIFO 확장 수 |
| `results/raw.csv` | 480행. 지도·방식마다 5개 시간(ns), 중앙값(ns), 최대 추적 바이트, 확장 수, 도달 여부와 거리 |
| `results/summary.csv` | 크기·벽 확률·성공 여부·방법별 중앙값. all은 해당 축 전체, success는 도착 가능, failure는 도착 불가다. |
| `results/paired.csv`, `results/detour.csv` | 지도별 속도·확장 수·메모리 비교. direct는 맨해튼 거리와 최단 거리가 같은 경우, detour는 더 긴 경우, unreachable은 도착 불가다. |
| `results/verification.png` | 제출 데이터의 검증 명령을 실행한 터미널 화면 기록 |

## 6. 결과 해석과 출처

160건 중 133건이 연결되었다. 연결된 133건에서 A*의 확장 수는 모두 BFS보다 작았지만 속도에서는 130건만 앞섰다. 나머지 세 건은 우회가 필요했다. 도착하지 못하는 27건에서는 세 방법이 같은 수의 칸을 확장했다. 시간 비교는 저장된 측정에 대한 설명이다.

- [Red Blob Games, Introduction to the A* Algorithm](https://www.redblobgames.com/pathfinding/a-star/introduction.html)
- [Amit Patel, Heuristics](https://theory.stanford.edu/~amitp/GameProgramming/Heuristics.html)
- [Python 3.12, time](https://docs.python.org/3.12/library/time.html)와 [tracemalloc](https://docs.python.org/3.12/library/tracemalloc.html)

개념과 측정 API를 위 자료에서 참고했다. 탐색과 검증 코드는 과제용으로 작성했다. 외부 경로 탐색 라이브러리는 사용하지 않았다. ChatGPT에 중간제출 기획과 최종 안내에 따른 구현, 실행, 검증, 결과 분석 및 보고서 작성을 요청했다.

## 7. 별도 재현 실험

보고서 표와 그래프의 기준은 `results/`에 담긴 첫 실험이다. 동일한 코드를 새 폴더에 풀어 처음부터 측정한 두 번째 실험은 `replication/`에 별도로 보관했다. 두 결과를 합산하지 않았다. 첫 실험과 같은 형식의 입력 목록, 환경 정보, 원시 CSV, 요약 CSV가 들어 있다.

```bash
python3 analyze.py --data replication --verify
python3 compare_runs.py
```

480건의 도달 여부·최단 거리·확장 수가 같았다. 가장 빠른 방법은 160건 중 158건에서 같았다. 도착 불가 중 (60, 30%, 0)과 (240, 30%, 7)에서 1위가 BFS에서 다익스트라로 바뀌었다. 재측정한 결과를 직접 비교하려면 전체 실험 후 `python3 compare_runs.py --other rerun`을 실행한다. 실행 시간과 메모리의 일치는 통과 조건에 넣지 않았다.
