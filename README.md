# 손현준 | HW/FW Engineering Portfolio

**하드웨어를 이해하고, 제어를 통해 동작을 구현하는 엔지니어를 목표로 합니다.**

호서대학교 정보통신공학 전공 · 2027년 2월 졸업 예정

[공개용 PDF 포트폴리오](portfolio/portfolio-public.pdf)

## 대표 프로젝트

| 프로젝트 | 핵심 경험 및 성과 | 시연 영상 |
|---|---|---|
| [높이 조절 세면대](projects/assistive-washbasin/README.md) | Arduino · TB6600 · BOM · 제6회 보조기기 해커톤 우수상 | [프레임 연동](projects/assistive-washbasin/demo/washbasin-frame-demo.mp4) · [제어부 시험](projects/assistive-washbasin/demo/washbasin-control-demo.mp4) |
| [무선 Pan-Tilt 카메라](projects/wireless-pan-tilt/README.md) | Sense HAT · UDP · PWM · 센서 보정 및 떨림 개선 | [전체 동작](projects/wireless-pan-tilt/demo/pan-tilt-demo.mp4) · [카메라 미동작 상황](projects/wireless-pan-tilt/demo/pan-tilt-camera-off-test.mp4) |
| [ATmega128A 벽돌깨기](projects/atmega128a-breakout/README.md) | Timer0 인터럽트 · 멀티플렉싱 · 입력 및 게임 제어 | [게임 시연](projects/atmega128a-breakout/demo/breakout-demo.mp4) |
| [Raspberry Pi 자동문](projects/raspberry-pi-auto-door/README.md) | GPIO · 초음파 센서 · 서보 제어 및 상태 표시 | [제작 사진 및 기술 설명](projects/raspberry-pi-auto-door/README.md) |

각 프로젝트에서 담당 역할, 문제 해결 과정, 기술 사양, 결과 및 개선 방향을 확인할 수 있습니다. 시연 영상은 해당 프로젝트의 README에서 확인하거나 MP4 링크를 열어 다운로드할 수 있습니다.

## 활용 기술

| 분야 | 활용 기술 및 도구 |
|---|---|
| 프로그래밍 | C/C++, Python |
| 임베디드 시스템 | Arduino, Raspberry Pi, ATmega128A |
| 개발 환경 | Arduino IDE, Atmel Studio, Linux |
| 하드웨어 제어 | GPIO, PWM, Timer Interrupt, TB6600 |
| 통신 및 네트워크 | UART, Bluetooth, TCP/IP, UDP, Wireshark |
| 회로 분석 및 측정 | OrCAD, PSpice, 오실로스코프 |
| HW 개발 및 검증 | BOM, 데이터시트, 부품 승인원, 기능 시험 |

## 수상 및 교육 이력

### 제6회 보조기기 해커톤 우수상
- 주최 기관: 국립재활원
- 수상 일자: 2025.08.29
- 프로젝트: 사용자 맞춤형 높이 조절 세면대
- 담당 업무: 임베디드 제어, 하드웨어 구성, 부품 구매 및 BOM 관리
- 주요 경험: 스텝모터 제어, 기구부 연동, 분야별 팀원과의 협업 및 시제품 제작

### HW개발 직무부트캠프 수료
- 교육 기관: 코멘토
- 교육 기간: 2026.06.28 ~ 2026.07.26
- 교육 과정: HW개발 엔지니어가 알려주는 회로 개발 직무의 커리어
- 주요 학습 내용
  - BOM 작성 및 전자부품 관리
  - 부품 승인원 검토 및 데이터시트 분석
  - 하드웨어 개발 과정 및 부품 선정 기준 학습
  - 발열, 신호, 충전 및 회로 관련 문제 검토

## 어학 및 자격

- OPIc IM2 (영어)
- 자동차운전면허 1종 보통




## 작성 및 검증 범위

기존 프로젝트 자료와 실제 소스코드를 기반으로 사후 정리한 포트폴리오입니다. 생성형 AI를 코드 구현에 보조적으로 활용했으며 실제 장비를 재계측하지는 않았습니다. 영상은 당시 촬영 자료에서 주요 구간을 선별한 편집본입니다(원래 동작 속도 유지, 음성 제거). 편집본은 연속 시험이나 정량 측정의 증거가 아닙니다.

팀 프로젝트 원본 코드와 구매 증빙, 개인 연락처는 제외했습니다. 자동문은 원본 코드와 최종 동작 영상이 미확보 상태로, 제작 사진과 회고를 바탕으로 기술 내용을 정리했습니다.
