# Kế hoạch benchmark Linux có giới hạn — chờ chủ sở hữu phê duyệt

## Phạm vi và ngân sách đề xuất

- Checkout yêu cầu: `cb5eba4ad4296e10733f5f4db91796dc2010b627`, nhánh gốc `bt6/wp05-07`.
- Một máy AWS Spot `t3.large`, tối đa 1 giờ, giá Spot tối đa `$0.05/giờ`; tối đa `$0.10` cho compute và volume tạm. Không gửi dữ liệu qua Internet ngoài thao tác clone/pip đã được chủ sở hữu cho phép. Nếu giá hoặc tài nguyên không đáp ứng các giới hạn này thì không chạy.
- Lease cứng: user-data tắt máy sau 55 phút; EC2 được cấu hình để hành động shutdown của khách chuyển thành terminate. Người vận hành phải terminate ngay sau khi thu artifact, kể cả khi lệnh benchmark lỗi.
- Chưa tạo VM. Cần chủ sở hữu cấp repo URL, AMI ID, subnet, security group, SSH key và chấp thuận chi phí trước khi chạy các lệnh dưới đây.

## Lệnh trên máy điều khiển sau khi được duyệt

Điền các giá trị đã được chủ sở hữu cấp; không mở rộng thời gian, kích thước máy hoặc giá Spot.

```bash
set -euo pipefail
export AWS_REGION=us-east-1
export REPO_URL='<owner-approved-repository-url>'
export AMI_ID='<owner-approved-amazon-linux-ami-id>'
export SUBNET_ID='<owner-approved-subnet-id>'
export SECURITY_GROUP_ID='<owner-approved-security-group-id>'
export KEY_NAME='<owner-approved-ssh-key-name>'
export SSH_KEY_FILE='<owner-approved-private-key-file>'
export MAX_SPOT_PRICE=0.05

LEASE_SCRIPT=$(mktemp)
cat > "$LEASE_SCRIPT" <<'EOF'
#!/bin/bash
shutdown -h +55
EOF

INSTANCE_ID=$(aws ec2 run-instances \
  --region "$AWS_REGION" \
  --image-id "$AMI_ID" \
  --instance-type t3.large \
  --key-name "$KEY_NAME" \
  --network-interfaces "DeviceIndex=0,SubnetId=$SUBNET_ID,Groups=$SECURITY_GROUP_ID,AssociatePublicIpAddress=true" \
  --instance-market-options "MarketType=spot,SpotOptions={MaxPrice=$MAX_SPOT_PRICE,SpotInstanceType=one-time,InstanceInterruptionBehavior=terminate}" \
  --instance-initiated-shutdown-behavior terminate \
  --block-device-mappings 'DeviceName=/dev/xvda,Ebs={VolumeSize=8,VolumeType=gp3,DeleteOnTermination=true}' \
  --user-data "file://$LEASE_SCRIPT" \
  --tag-specifications 'ResourceType=instance,Tags=[{Key=Name,Value=bt-wp06-benchmark},{Key=WorkPackage,Value=BT-WP06},{Key=LeaseMinutes,Value=55}]' \
  --query 'Instances[0].InstanceId' --output text)
rm -f "$LEASE_SCRIPT"
printf 'Instance lease ID: %s\n' "$INSTANCE_ID"
aws ec2 wait instance-running --region "$AWS_REGION" --instance-ids "$INSTANCE_ID"
PUBLIC_IP=$(aws ec2 describe-instances --region "$AWS_REGION" --instance-ids "$INSTANCE_ID" \
  --query 'Reservations[0].Instances[0].PublicIpAddress' --output text)
printf 'Connect only to approved host: %s\n' "$PUBLIC_IP"
ssh -i "$SSH_KEY_FILE" "ec2-user@$PUBLIC_IP"
```

## Lệnh benchmark trên Linux

Sau khi truy cập máy được cấp, cài dependency và chạy cohort hữu hạn. Kết quả được ghi dưới đúng thư mục artifact WP06; copy về kho sau khi ngắt máy chỉ theo quy trình lưu trữ đã được duyệt.

```bash
set -euo pipefail
export REPO_URL='<owner-approved-repository-url>'
git clone --branch bt6/wp05-07 --single-branch "$REPO_URL" bt-wp06
cd bt-wp06
git checkout cb5eba4ad4296e10733f5f4db91796dc2010b627
test "$(git rev-parse HEAD)" = cb5eba4ad4296e10733f5f4db91796dc2010b627
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/run_bt_wp06_benchmark.py \
  --generalized --timeout 5 --ra-timeout 2 --max-ii 12 \
  --output-prefix docs/bt_wp06_generalized/20261216t1432z/results_linux_wp06
.venv/bin/python -m pytest -q tests/minimum_ii/test_bt6_*.py
shasum -a 256 docs/bt_wp06_generalized/20261216t1432z/results_linux_wp06.json
```

## Tắt máy và đối soát

Khi hoàn tất hoặc có lỗi, chạy từ máy điều khiển; không chờ hết lease nếu đã xong. Lệnh terminate là bắt buộc để dọn Spot instance và volume:

```bash
aws ec2 terminate-instances --region "$AWS_REGION" --instance-ids "$INSTANCE_ID"
aws ec2 wait instance-terminated --region "$AWS_REGION" --instance-ids "$INSTANCE_ID"
aws ec2 describe-instances --region "$AWS_REGION" --instance-ids "$INSTANCE_ID" \
  --query 'Reservations[0].Instances[0].State.Name' --output text
```

Trạng thái cuối phải là `terminated`. Lưu `results_linux_wp06.json`, stdout pytest, SHA-256 và instance ID vào hồ sơ được chủ sở hữu chỉ định; sau đó đối chiếu thời lượng thực với lease và mức giá Spot. Kế hoạch này chưa được thực thi và đang chờ chủ sở hữu phê duyệt.
