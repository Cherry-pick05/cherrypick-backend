# 미디어(이미지) 업로드 API

본 문서는 CherryPick 앱에서 이미지를 LocalStack(S3 호환) 스토리지에 업로드하기 위한 API를 정리한 문서입니다. 로컬 개발 환경에서는 LocalStack을 사용하며, 프로덕션 환경에서는 AWS S3를 사용합니다.

---

## 0. 개요

### 아키텍처
- **로컬 개발**: LocalStack (Docker 컨테이너, 포트 4566)
- **프로덕션**: AWS S3 (ap-northeast-2 리전)
- **스토리지 버킷**: `cherrypick-item-crops` (설정 가능)

### 설정
- `AWS_ENDPOINT_URL`: LocalStack 엔드포인트 (기본값: `http://localhost:4566`)
- `S3_BUCKET`: S3 버킷 이름 (기본값: `cherrypick-item-crops`)
- `AWS_REGION`: AWS 리전 (기본값: `ap-northeast-2`)

### LocalStack 실행
```bash
docker-compose up localstack
```

LocalStack이 실행되면 S3 서비스가 `http://localhost:4566`에서 사용 가능합니다.

---

## 1. Presigned URL 생성

이미지를 직접 업로드하기 전에 presigned URL을 생성합니다. 이 URL을 사용하면 클라이언트가 서버를 거치지 않고 S3에 직접 업로드할 수 있습니다.

### 1.1 `POST /v1/media/presign`

| 항목 | 내용 |
| --- | --- |
| **경로** | `/v1/media/presign` |
| **메서드** | `POST` |
| **인증** | 디바이스 토큰 필요 (일반 API와 동일) |
| **Content-Type** | `application/json` |

#### Request Body

```json
{
  "content_type": "image/jpeg",
  "ext": "jpg"
}
```

| 필드 | 타입 | 필수 | 설명 |
| --- | --- | --- | --- |
| `content_type` | `string` | ✅ | 이미지 MIME 타입 (예: `image/jpeg`, `image/png`, `image/webp`) |
| `ext` | `"jpg" \| "jpeg" \| "png" \| "webp"` | ✅ | 파일 확장자 |

#### Response

```json
{
  "url": "http://localhost:4566/cherrypick-item-crops",
  "fields": {
    "key": "uploads/1703123456/abc123def456.jpg",
    "Content-Type": "image/jpeg",
    "AWSAccessKeyId": "...",
    "policy": "...",
    "signature": "..."
  },
  "key": "uploads/1703123456/abc123def456.jpg"
}
```

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `url` | `string` | 업로드 대상 URL (LocalStack 또는 S3 엔드포인트) |
| `fields` | `object` | multipart/form-data 업로드에 필요한 필드들 |
| `key` | `string` | S3 객체 키 (경로) |

**Presigned URL 유효 기간**: 300초 (5분)

#### 파일 경로 형식

생성되는 S3 키는 다음과 같은 형식을 따릅니다:
```
uploads/{timestamp}/{digest}.{ext}
```

- `timestamp`: Unix 타임스탬프 (초 단위)
- `digest`: SHA256 해시의 앞 16자리 (타임스탬프와 content_type 기반)
- `ext`: 요청한 확장자

#### 오류 코드

| 코드 | 설명 |
| --- | --- |
| `422` | Validation 오류 (잘못된 content_type 또는 ext) |
| `500` | S3 presign 생성 실패 (LocalStack 연결 오류 등) |

---

## 2. 이미지 업로드

Presigned URL을 받은 후, 클라이언트는 해당 URL로 multipart/form-data 형식으로 이미지를 직접 업로드합니다.

### 2.1 업로드 방법

#### cURL 예시

```bash
# 1. Presigned URL 생성
curl -X POST http://localhost:8000/v1/media/presign \
  -H "Content-Type: application/json" \
  -H "X-Device-UUID: your-device-uuid" \
  -H "X-Device-Token: your-device-token" \
  -d '{
    "content_type": "image/jpeg",
    "ext": "jpg"
  }'

# 응답에서 받은 url과 fields를 사용하여 업로드
curl -X POST http://localhost:4566/cherrypick-item-crops \
  -F "key=uploads/1703123456/abc123def456.jpg" \
  -F "Content-Type=image/jpeg" \
  -F "AWSAccessKeyId=..." \
  -F "policy=..." \
  -F "signature=..." \
  -F "file=@/path/to/image.jpg"
```

#### JavaScript 예시

```javascript
// 1. Presigned URL 생성
const presignResponse = await fetch('http://localhost:8000/v1/media/presign', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
    'X-Device-UUID': deviceUuid,
    'X-Device-Token': deviceToken,
  },
  body: JSON.stringify({
    content_type: 'image/jpeg',
    ext: 'jpg',
  }),
});

const { url, fields, key } = await presignResponse.json();

// 2. FormData 생성 및 업로드
const formData = new FormData();
Object.entries(fields).forEach(([k, v]) => {
  formData.append(k, v);
});
formData.append('file', imageFile);

const uploadResponse = await fetch(url, {
  method: 'POST',
  body: formData,
});

if (uploadResponse.ok) {
  console.log('Upload successful! Key:', key);
}
```

#### Python 예시

```python
import requests

# 1. Presigned URL 생성
presign_response = requests.post(
    'http://localhost:8000/v1/media/presign',
    headers={
        'Content-Type': 'application/json',
        'X-Device-UUID': device_uuid,
        'X-Device-Token': device_token,
    },
    json={
        'content_type': 'image/jpeg',
        'ext': 'jpg',
    },
)

presign_data = presign_response.json()
url = presign_data['url']
fields = presign_data['fields']
key = presign_data['key']

# 2. 파일 업로드
with open('image.jpg', 'rb') as f:
    files = {'file': f}
    upload_response = requests.post(url, data=fields, files=files)

if upload_response.status_code == 204:
    print(f'Upload successful! Key: {key}')
```

---

## 3. 이미지 제출

업로드가 완료된 이미지를 시스템에 등록합니다. 현재는 스텁(stub) 구현으로, 향후 SQS를 통한 비동기 처리 파이프라인으로 확장될 예정입니다.

### 3.1 `POST /v1/media/submit`

| 항목 | 내용 |
| --- | --- |
| **경로** | `/v1/media/submit` |
| **메서드** | `POST` |
| **인증** | 디바이스 토큰 필요 |

#### Request Body

```json
{
  "key": "uploads/1703123456/abc123def456.jpg",
  "trip_id": 123,
  "label_hint": "휴대폰 배터리"
}
```

| 필드 | 타입 | 필수 | 설명 |
| --- | --- | --- | --- |
| `key` | `string` | ✅ | 업로드된 이미지의 S3 키 (presign 응답에서 받은 값) |
| `trip_id` | `int \| null` | ❌ | 연결할 트립 ID |
| `label_hint` | `string \| null` | ❌ | 이미지 라벨 힌트 (선택적) |

#### Response

```json
{
  "status": "queued"
}
```

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `status` | `string` | 현재 항상 `"queued"` (비동기 처리 대기 중) |

#### 참고

- 현재는 단순히 `{"status": "queued"}`를 반환하는 스텁입니다.
- 향후 SQS를 통해 이미지 처리 파이프라인으로 전달될 예정입니다.
- 처리된 이미지는 `item_images` 테이블에 저장되며, Rekognition 라벨링 등의 후처리가 수행됩니다.

---

## 4. 데이터베이스 스키마

업로드된 이미지 정보는 `item_images` 테이블에 저장됩니다.

### 4.1 `item_images` 테이블

| 컬럼 | 타입 | 설명 |
| --- | --- | --- |
| `image_id` | `BIGINT` | 이미지 ID (PK, 자동 증가) |
| `s3_key` | `VARCHAR(512)` | S3 객체 키 (고유) |
| `status` | `ENUM` | 상태: `uploaded`, `queued`, `processed`, `failed` |
| `mime_type` | `VARCHAR(64)` | MIME 타입 |
| `width` | `INT` | 이미지 너비 (픽셀) |
| `height` | `INT` | 이미지 높이 (픽셀) |
| `rekognition_labels` | `JSON` | AWS Rekognition 라벨 결과 |
| `user_id` | `BIGINT` | 사용자 ID (FK) |
| `trip_id` | `BIGINT` | 트립 ID (FK, 선택) |
| `created_at` | `TIMESTAMP` | 생성 시각 |

---

## 5. 전체 플로우 예시

1. **Presigned URL 요청**
   ```bash
   POST /v1/media/presign
   → { "url": "...", "fields": {...}, "key": "uploads/..." }
   ```

2. **이미지 직접 업로드** (클라이언트 → S3/LocalStack)
   ```bash
   POST {url} (multipart/form-data)
   → 204 No Content (성공)
   ```

3. **이미지 제출** (선택적, 향후 처리 파이프라인 연동)
   ```bash
   POST /v1/media/submit
   → { "status": "queued" }
   ```

---

## 6. LocalStack 설정 및 테스트

### 6.1 LocalStack 시작

```bash
# docker-compose를 사용하는 경우
docker-compose up -d localstack

# 또는 직접 실행
docker run -d \
  -p 4566:4566 \
  -e SERVICES=s3 \
  -e AWS_DEFAULT_REGION=ap-northeast-2 \
  localstack/localstack:3.6
```

### 6.2 버킷 생성 (초기 설정)

LocalStack이 처음 실행될 때는 버킷이 없을 수 있으므로, 필요 시 버킷을 생성해야 합니다.

```bash
# AWS CLI 사용 (LocalStack 엔드포인트 지정)
aws --endpoint-url=http://localhost:4566 s3 mb s3://cherrypick-item-crops

# 또는 boto3 스크립트 사용
python -c "
import boto3
client = boto3.client('s3', endpoint_url='http://localhost:4566')
client.create_bucket(Bucket='cherrypick-item-crops')
"
```

### 6.3 업로드된 파일 확인

```bash
# 버킷 내 파일 목록 조회
aws --endpoint-url=http://localhost:4566 s3 ls s3://cherrypick-item-crops/uploads/

# 특정 파일 다운로드
aws --endpoint-url=http://localhost:4566 s3 cp s3://cherrypick-item-crops/uploads/1703123456/abc123.jpg ./
```

---

## 7. 주의사항

1. **Presigned URL 만료**: Presigned URL은 5분 후 만료되므로, 생성 후 빠르게 업로드해야 합니다.

2. **Content-Type 검증**: Presigned URL 생성 시 지정한 `content_type`과 실제 업로드하는 파일의 Content-Type이 일치해야 합니다.

3. **LocalStack 데이터 영속성**: LocalStack 컨테이너를 재시작하면 데이터가 사라질 수 있습니다. 개발 환경에서는 `localstackdata` 볼륨을 사용하여 데이터를 보존할 수 있습니다.

4. **프로덕션 환경**: 프로덕션에서는 `AWS_ENDPOINT_URL`을 `null`로 설정하거나 제거하여 실제 AWS S3를 사용하도록 해야 합니다.

---

## 8. 오류 해결

### 8.1 "presign failed" 오류

- LocalStack이 실행 중인지 확인: `docker ps | grep localstack`
- 버킷이 생성되어 있는지 확인: `aws --endpoint-url=http://localhost:4566 s3 ls`
- 환경 변수 `AWS_ENDPOINT_URL`이 올바르게 설정되어 있는지 확인

### 8.2 업로드 실패 (403 Forbidden)

- Presigned URL이 만료되지 않았는지 확인 (5분 이내)
- `fields`의 모든 필드가 FormData에 포함되어 있는지 확인
- Content-Type이 presign 요청 시 지정한 값과 일치하는지 확인

### 8.3 버킷이 존재하지 않음

- LocalStack 초기화 시 버킷이 자동 생성되지 않으므로, 수동으로 생성해야 합니다.

---

이 문서는 `2025-01-XX` 기준 코드(`main` 브랜치)와 동일합니다. 새로운 엔드포인트가 추가되거나 스키마가 변경되면 본 파일을 함께 업데이트 해주세요.



