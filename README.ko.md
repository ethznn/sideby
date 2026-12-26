# Sideby for Mac

작업은 갈아타고. 화면은 따라오고.

Sideby는 유료 앱(US$12.99 한 번 결제, 7일 체험)이며, 앱 자체는 오픈소스가 아닙니다.

[홈페이지](https://sidebymac.app/ko/) · [English](README.md)

Sideby는 함께 쓰는 macOS Space를 연결해, 여러 모니터를 다음 작업으로 한 번에 전환합니다. 같은 데스크탑의 서로 다른 창 배치를 저장하고, 큰 화면 미리보기에서 돌아갈 작업을 고를 수 있습니다.

[7일 체험판 다운로드](https://github.com/ethznn/sideby/releases/latest/download/Sideby.dmg) · [Sideby 구매](https://checkout.dodopayments.com/buy/pdt_0NsE1BI1QjY6sK2EF51FN?quantity=1&singlePage=true&showDiscounts=false&metadata_source=github-readme-ko)

US$12.99 일회성 구매로 한 사람이 Mac 최대 2대에서 사용할 수 있습니다. 향후 모든 업데이트가 포함되며 구매 후 7일 이내에 전액 환불을 요청할 수 있습니다. [라이선스 조건](https://sidebymac.app/ko/terms/)

## 주요 기능

![번호와 구성 이름이 미리보기 위에 표시된 두 열의 Sideby 갤러리](docs/images/sideby-gallery-ko.png)

- 여러 모니터의 연결된 Space를 함께 전환합니다.
- 같은 일반 데스크탑에 창 위치와 크기가 다른 구성을 저장합니다.
- **⌥⇧Space**를 길게 눌러 갤러리를 엽니다. 왼쪽부터 번호순으로 놓인 구성을 보고 미리보기를 누르거나 해당 숫자키를 누르세요. 두 손가락으로 좌우로 쓸어 페이지를 넘길 수 있습니다.
- 메뉴 막대에서 Space 연결을 편집합니다.

macOS 14 이상을 사용하는 Apple Silicon Mac을 지원합니다. 창 배치는 이동한 데스크탑에 남아 있는 저장된 창을 대상으로 복원합니다. 앱·문서·탭을 다시 열거나 다른 Space의 창을 가져오지는 않습니다. 전체 화면 앱은 Space만 전환합니다. 창 배치 복원은 Stage Manager를 끈 상태를 지원하며 앱의 창 크기 제한에 영향을 받을 수 있습니다.

## 개인정보와 권한 안내

전역 입력과 창 배치 복원에 손쉬운 사용, Space 이동에 화면 전환 접근을 사용합니다. 일부 전환에는 System Events 자동화도 필요합니다. 화면 기록은 미리보기를 허용할 때 요청하는 선택 권한입니다.

손쉬운 사용은 macOS 27.0–27.2에서는 기기 제어 및 데이터 접근, 27.3 이상에서는 시스템 및 앱 보호 기능 오버라이드라는 이름으로 표시됩니다. macOS 27.3 이상에서는 이 목록에 Sideby를 추가하고, 앱을 고르지 말고 Mac 전체에 허용하세요. macOS는 이런 앱이 Mac을 제어하고 키 입력을 볼 수 있다고 경고합니다. Sideby는 이 권한을 단축키, Space 전환, 저장한 위치로 창을 되돌리는 데만 씁니다. 입력한 내용을 기록하거나 보내지 않습니다.

일반 미리보기는 메모리에만 보관합니다. 직접 저장한 구성의 이미지와 창 정보는 Mac에 보관하며, 미리보기를 꺼도 저장된 구성의 이미지는 남습니다. 이미지나 입력 내용을 서버로 보내지 않습니다.

## 이 저장소

이 저장소에는 제품 소개 사이트가 있으며 앱 소스와 설치 파일은 포함하지 않습니다. 저장소의 MIT 라이선스는 이 사이트의 소스에 적용됩니다. 로컬 빌드와 확인 방법은 [홈페이지 관리 문서](docs/WEBSITE.md)를 참고하세요.
