# 2026-12-21 RSA 公钥密码

零依赖的**教学版 RSA 公钥密码**实现，仅使用 Python 标准库（`hashlib` / `random`，
Python 内置大整数与三参数 `pow`）。覆盖素性检测、密钥生成、整数/字节加解密以及
基于 SHA-256 的数字签名与验签。

> 安全提示：本实现是 **textbook RSA（无 OAEP/PSS 填充）**，密钥规模也偏小，
> 仅用于学习原理，**严禁直接用于生产**；真实系统请使用经过审计的密码库。

## 功能

- **数论工具**：欧几里得 `gcd`、扩展欧几里得 `extended_gcd`、模逆 `mod_inverse`；
- **素性检测**：`is_prime` 先做小素数试除，再用 Miller-Rabin 多轮随机基检测
  （合数通过全部轮次的概率 ≤ 4^-rounds），能正确识别卡迈克尔数（如 561）；
- **素数生成**：`generate_prime(bits)` 在指定位数区间内取奇数并检测，固定随机源可复现；
- **密钥生成**：`generate_keypair(bits)` 生成两个素数 p、q，模数 n=p·q，
  公钥指数默认 e=65537，自动重选直到 gcd(e, φ(n))=1，再求私钥 d ≡ e⁻¹ (mod φ(n))；
- **加解密**：公钥加密 `c = m^e mod n`，私钥解密 `m = c^d mod n`；支持整数与字节两种接口；
- **数字签名**：对消息 SHA-256 摘要做私钥变换，验签用公钥恢复摘要并比对，篡改即失败。

## 运行方式

```powershell
# 进入本目录
cd apps/2026-12-21-rsa

# 运行单元测试
python -m unittest test_rsa -v

# 快速体验
python -c "from rsa import generate_keypair, encrypt_int, decrypt_int; pub,priv=generate_keypair(bits=64, random_state=7); c=encrypt_int(12345, pub); print(c, decrypt_int(c, priv))"
```

真实输出（128 位模数，两个 64 位素数）：

```text
cipher     = 82766860384907180613686466723099219833
decrypted  = 12345
bytes 往返 = b'hello rsa'
签名验签   = True；篡改后 = False
```

## 实现要点

- **Miller-Rabin**：把 n-1 写成 d·2^s（d 为奇数），对随机基 a 计算 x=a^d mod n，
  再逐次平方，若始终不出现 n-1 则判定合数；模幂全部走内置 `pow(base, exp, mod)`，
  高效且避免大数中间膨胀；
- **模逆**：扩展欧几里得返回系数 x 使 a·x + m·y = gcd(a,m)，当 gcd=1 时 x 即逆元，
  不互素则抛 `ValueError`；
- **密钥生成循环**：保证 p≠q 且 gcd(e, φ(n))=1，否则重新选素数；
- **字节接口**：`int.from_bytes` / `to_bytes` 转换，密文输出与模数等长的定长块；
  因整数不携带长度信息，解密会去掉前导零，**不以 `\x00` 开头**的消息可严格往返，
  定长块场景请用整数接口自行处理填充；
- **签名**：SHA-256 摘要转整数后用私钥变换，验签比对恢复出的摘要；
  签名需要模数大于 2^256，故示例用 256 位素数（约 512 位模数）。

## 测试设计

`test_rsa.py` 共 27 个用例，覆盖：gcd/扩展欧几里得/模逆（含无解）、已知素数与合数、
卡迈克尔数与梅森素数的 Miller-Rabin 判定、素数生成位数与合法性、
维基百科教科书 RSA 标准向量（p=61, q=53, n=3233, e=17, d=2753，m=65→c=2790）、
密钥结构与同种子确定性、整数/字节加解密往返与各类越界、签名验签与篡改检测、
跨密钥不兼容隔离。

## 适用场景与局限

适合理解公钥密码的数学原理、密钥协商与数字签名的基本流程。局限：textbook RSA 具有
确定性、无填充，易受选择密文与常见攻击；密钥偏小、无分块与随机化；工程上应使用
OAEP 加密、PSS 签名、2048 位以上密钥，并优先选用成熟密码库。
