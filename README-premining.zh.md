# Premining 使用说明

安装 `requirements.txt` 中的依赖后，直接运行 `main.py`。常用参数集中在 `system_config.ini`。

- 在 `[AttackSettings]` 中，`premining_start_height=0` 表示从创世块开始预挖矿。`premining_end_condition='round'` 和 `premining_target_round=2000` 表示在第 2000 轮末检查网络。
- 默认有 100 名等算力矿工，其中 15 名为攻击者。按每轮 0.2 秒计算，平均 65 轮出块对应 13 秒，传播延迟 10 轮对应 2 秒。`N=5` 表示目标块加 5 个后继块，共 6 次确认。`Ng=50`。
- 在 `[PreminingBatch]` 中，`trials=1` 时使用随机种子运行一次。默认摘要为 `Results/single_R2000/latest.json`，相同轮次再次运行会更新摘要。设置 `trials>1` 即可批量运行。

第 R 轮所有矿工挖矿并处理完网络传播后，检查是否仍有诚实区块未送达其他诚实矿工，包括分叉块。若有，放弃整条预挖历史，换种子从创世块开始，仍在第 R 轮检查。作废路径不进入成功、失败或领先量分布。连续 1000 次拒绝、运行超限或其他异常均报错，不当作攻击失败。默认网络为 DeterPropNetwork。

批量记录中的 `seed` 是初始种子，`warmup_rejections` 是本次有效攻击之前的作废次数，`accepted_seed` 是最终路径使用的种子，`end_round` 和 `end_height` 分别记录实际轮次及高度。复现时使用原始 seed。每次重试使用 seed + 重试次数 × 2³²，同时将路径种子写入创世块内容，避免固定矿工编号下重复相同的 PoW 轨迹。

检查轮次按 ChainXim 的仿真轮数计量。旧理论比较脚本仅适用于高度模式。

Premining 是双花攻击正式开始前的私有挖矿阶段。攻击者提前维护一条私有链，希望在双花目标出现时获得领先优势。

当前功能仅用于 `DoubleSpending`，支持：

- 单次仿真中的高度结束模式和轮次结束模式；
- 通过 `system_config.ini` 配置的轮次或高度批量试验；
- 每次攻击的成功/失败结果和 premining 结束 lead 统计；
- 多个参数组以及多个独立 `main.py` 进程并行运行。

## 一、Premining 的执行过程

启用 premining 后，攻击者按照以下过程工作：

1. 在攻击者观察到的诚实链高度达到 `premining_start_height` 前，攻击者不进行私有 premining。
2. 达到开始高度后，攻击者从当前诚实链头开始维护私有链。
3. 每轮开始时，如果攻击者私有链落后于其当前观察到的诚实链，攻击者先采用诚实链，再继续私有挖矿。
4. 满足结束条件后进入正常双花攻击阶段。

这里的“诚实链高度”指攻击模块维护的 `honest_chain`，它由攻击者本地接收到的区块更新。因此，在 bounded-delay 网络中，高度模式不是在某个诚实矿工刚产生目标区块的瞬间结束，而是在攻击者收到并观察到该高度区块后结束。

### 1. 按高度结束

当攻击者观察到的诚实链达到 `premining_target_height` 时：

- 该高度的诚实区块直接成为双花目标；
- 攻击阶段从 `PREMINING` 切换到 `DOUBLE_SPENDING`；
- `Premining End Lead` 在阶段切换瞬间记录，早于该轮后续的正常双花挖矿。

例如目标高度为 30：

```text
诚实矿工产生 H30
    ↓ 网络传播
攻击者接收并把 H30 更新到其 honest_chain
    ↓
记录 premining_end_lead
    ↓
以 H30 为双花目标进入正常攻击
```

### 2. 按轮次结束

当轮次达到 `premining_target_round` 时：

- 先记录当前诚实链头和 premining lead；
- 攻击者不会停止挖矿，而是继续维护私有链；
- 在当前诚实链上选取目标轮次之后产生的第一个诚实区块，允许旧边界块被同高度分叉替换；
- 时间戳仍等于目标轮次的区块属于结束边界，不作为目标。

## 二、单次仿真配置

### 1. 在 `system_config.ini` 中配置

改用旧高度模式时，在 `[AttackSettings]` 中设置：

```ini
attack_type = DoubleSpending
attack_arg = {'Ng': 20,
              'premining_enabled': True,
              'premining_start_height': 1,
              'premining_end_condition': 'height',
              'premining_target_height': 30}
```

主要参数如下：

| 参数 | 说明 |
| --- | --- |
| `premining_enabled` | 本包已开启 premining，省略该键时关闭 |
| `premining_start_height` | 攻击者观察到该诚实链高度后开始 premining |
| `premining_end_condition` | `height` 或 `round`，默认 `round` |
| `premining_target_height` | 高度模式的目标高度，必须不小于开始高度 |
| `premining_target_round` | 轮次模式的结束轮次 |
| `Ng` | 攻击链允许落后的最大区块数 |
| `N` | 交易确认深度，来自 `[ConsensusSettings]` 或命令行 `-N` |

轮次模式示例：

```ini
attack_type = DoubleSpending
attack_arg = {'Ng': 20,
              'premining_enabled': True,
              'premining_start_height': 0,
              'premining_end_condition': 'round',
              'premining_target_round': 2000}
```

关闭 premining：

```ini
attack_arg = {'Ng': 20, 'premining_enabled': False}
```

不填写任何 `premining_*` 参数时，premining 默认关闭。

### 2. 使用命令行覆盖配置

`main.py` 提供以下选项：

```text
--premining / --no-premining
--premining-start-height
--premining-end-condition {height,round}
--premining-target-height
--premining-target-round
```

高度模式示例：

```powershell
python main.py `
  --attack_type DoubleSpending `
  --miner_num 14 `
  --adver_num 4 `
  -N 3 `
  -Ng 20 `
  --premining `
  --premining-start-height 1 `
  --premining-end-condition height `
  --premining-target-height 30 `
  --seed 10000
```

附带命令行参数时，程序使用相应的命令行设置。

### 3. 单次结果

攻击统计中包含：

- `Premining End Condition`：结束方式；
- `Premining Max Lead`：premining 期间最大领先区块数；
- `Premining End Height`：结束时攻击者观察到的诚实链高度；
- `Premining End Lead`：阶段切换瞬间的攻击链高度减诚实链高度；
- `attack_success`、`attack_fail` 和 `Attack times`：攻击结果。



## 三、在 `main.py` 中直接运行批量试验

批量入口是：

```python
premining_double_spending_attack(...)
```

每次试验都会：

1. 启动一个全新的 `main.py` 子进程；
2. 使用独立种子；
3. 使用 `DoubleSpending` 并开启 premining，默认在指定轮次筛选；
4. 在恰好一次攻击成功或失败后结束；
5. 立即把结果追加到该攻击者数量对应的 TXT 文件。

### 批量配置

在 `system_config.ini` 的 `[PreminingBatch]` 中把 `trials` 改为大于 1 的次数。`max_workers` 控制并发数，`seed` 指定首个试验的初始种子。每批在 `Results/premining_batches` 下创建独立目录，保存配置快照和逐次记录。重跑同一配置会复用种子序列，如需追加独立样本，请使用不重叠的种子区间。

以下参数仅供可选的 JSON 多参数接口使用。

### 每个参数组支持的主要参数

| 参数 | 说明 |
| --- | --- |
| `adver_num` | 攻击者矿工数，必须为正数，也是文件名的一部分 |
| `trials` | 该组试验次数；`runs` 是兼容别名 |
| `seed` | 第一轮试验的种子；第 `i` 次使用 `seed+i-1` |
| `honest_num` | 固定诚实矿工数；总矿工数自动设为 `honest_num+adver_num` |
| `miner_num` | 固定总矿工数；诚实矿工数为 `miner_num-adver_num` |
| `premining_target_round` | 轮次模式的检查轮，默认 2000 |
| `attack_height` | 显式设置 `premining_end_condition='height'` 时必填，也可使用 `premining_target_height` |
| `start_height` | 开始高度，默认 0；也可使用 `premining_start_height` |
| `Ng` | 双花失败边界；小写 `ng` 也是兼容别名 |
| `N` | 交易确认深度 |
| `total_round` | 单次试验允许的最大轮数 |
| `difficulty` | 可选 PoW 难度，会转换为 `target` |

参数组还可以传入普通 `main.py` 支持的其他配置，例如 `q_ave`、`target` 或网络参数。

不要在同一参数组中同时依赖 `honest_num` 和 `miner_num`。设置 `honest_num` 时，它优先决定总矿工数。为了让 TXT 中的诚实矿工数明确，建议始终设置两者之一。

### 固定诚实矿工数与固定总矿工数

固定诚实矿工数：

```python
'defaults': {
    'honest_num': 10,
    ...
}
```

此时：

```text
miner_num = honest_num + adver_num
```

固定总矿工数：

```python
'defaults': {
    'miner_num': 20,
    ...
}
```

此时：

```text
honest_num = miner_num - adver_num
```

要求 `miner_num > adver_num`。

### 种子含义

`seed` 是每组的起始种子，不是所有试验固定使用同一个种子。例如：

```python
'trials': 5000,
'seed': 10000,
```

会产生：

```text
trial 1    -> seed 10000
trial 2    -> seed 10001
...
trial 5000 -> seed 14999
```

不同参数组使用相同的起始种子和试验次数，可以在改变攻击者数量时使用相同的种子序列。

### 是否保留单次运行目录

默认配置：

```python
'keep_run_results': False
```

所有子进程的中间目录位于临时目录，批量试验结束后删除。设置为 `True` 时，中间目录保存在：

```text
<output_dir>/run_data_YYYYMMDD-HHMMSS/
```

其中可包含每次试验的 `case.json`、`single_attack_result.json` 和 `main.log`。5000 次试验会产生大量小文件，通常建议保持 `False`。


## 五、TXT 记录文件

每个攻击者数量对应一个文件，例如 adver_15.txt。
