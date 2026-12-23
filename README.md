<div align="center">

# Orbia: Do Generated Videos Form a Consistent 3D World?

[![arXiv](https://img.shields.io/badge/arXiv-2610.20693-B31B1B)](https://arxiv.org/pdf/2610.20693)
[![Project Page](https://img.shields.io/badge/Project-Page-4285F4)](https://orbia-bench.github.io/)
[![Dataset](https://img.shields.io/badge/Dataset-HuggingFace-FF9D00?logo=huggingface&logoColor=white)](https://huggingface.co/datasets/Orbia/Orbia)
[![License](https://img.shields.io/badge/License-Apache--2.0-lightgrey)](LICENSE)

### **ICLR 2027**

</div>

![ORBIA overview](assets/overview.png)

**ORBIA** is a benchmark for the 3D consistency of interactive video world models. Given an input image, a scene caption and a camera trajectory, a world model should not only produce good-looking video that follows the controls, but also keep the scene it was given, remember the content it generated, and produce views that form one consistent 3D world. ORBIA evaluates these properties with registered RGB-D references, annotated anchors and controlled revisits.

## Updates

- **2026-12-22:** Released **ORBIA v1.1** with [release notes](docs/v1.1.md), added Canova-Space and [WorldVerse](https://world-verse.github.io), expanded [Orbia/Orbia-videos](https://huggingface.co/datasets/Orbia/Orbia-videos), and refreshed all 33 models on the [leaderboard](https://orbia-bench.github.io/#leaderboard).
- **2026-12-17:** **ORBIA** has been accepted to **ICLR 2027**.
- **2026-12-08:** Added [Atlas](https://www.worldlabs.ai/blog/atlas) from World Labs to the [leaderboard](https://orbia-bench.github.io/#leaderboard).
- **2026-11-20:** Released the generated videos used in our evaluation at [Orbia/Orbia-videos](https://huggingface.co/datasets/Orbia/Orbia-videos).
- **2026-11-04:** Added [Hy-Nomas](https://hy-nomas.hy.tencent.com/) to the leaderboard.
- **2026-10-30:** Added [WorldCrafter](https://github.com/TencentARC/WorldCrafter) to the leaderboard.

## Highlights

- **Three dimensions of 3D consistency.** We separate *input preservation* (does the model keep the scene and landmarks in the input image?), *generated-content persistence* (does newly generated content stay the same when the camera comes back?) and *3D self-consistency* (do the generated views agree in geometry and support a shared 3D reconstruction?).
- **Exploration-and-revisit trajectories.** Six trajectory templates (forward–backward, lateral, yaw, arc, orbit, peek) move the camera away from the input view, revisit regions outside it, and return to the start. Each case comes in a 22-second version and a minute-long version with three revisits.
- **Reference-grounded evaluation.** Every case has registered RGB-D views at the input and query poses and verified *anchors*, i.e. distinctive static objects, so preservation is measured against real references and per landmark rather than by a single image-level score.
- **Diverse, curated data.** 720 cases from ScanNet++, SpatialVID, Sekai, MiraData, our own recordings and 48 Unreal Engine environments, selected from over 110,000 source samples with over 300 hours of annotation and review.
- **Works with any world model.** Adapters for camera-conditioned, action-conditioned and image+text-to-video models.

This repository contains the evaluation code, the model adapters, and the data construction pipelines for real videos and Unreal Engine.


## Citation
If you find this work useful for your research, kindly consider citing our paper:

```bibtex
@article{lu2026orbia,
    title   = {Orbia: Do Generated Videos Form a Consistent {3D} World?},
    author  = {Dongyue Lu and Guian Fang and Hur Lim and Yonggang Wu and Yanrong Wang and Hongshan Chen and Shengju Qian and Yue Liao and Wei Chow and Lingdong Kong and Tianxin Huang and Yu Yang and Hongji Yang and Junchao Huang and Ao Liang and Yihao Wang and Zihan Wang and Rong Li and Hanlin Chen and Xin Wang and Wei Tsang Ooi and Mike Zheng Shou and Shuicheng Yan},
    journal = {arXiv preprint arXiv:2610.20693},
    year    = {2026}
}
```
```bibtex
@article{survey_3d_4d_world_models,
    title   = {{3D} and {4D} World Modeling: A Survey},
    author  = {Lingdong Kong and Yu Yang and Jianbiao Mei and Youquan Liu and Ao Liang and Dekai Zhu and Dongyue Lu and Wei Yin and Xiaotao Hu and Mingkai Jia and Junyuan Deng and Kaiwen Zhang and Yang Wu and Tianyi Yan and Shenyuan Gao and Song Wang and Linfeng Li and Liang Pan and Yong Liu and Jianke Zhu and Wei Tsang Ooi and Steven C. H. Hoi and Ziwei Liu},
    journal = {arXiv preprint arXiv:2509.07996},
    year    = {2025}
}
```


## Evaluation Dimensions

| Tier | Dimension | Metrics | Weight |
| --- | --- | --- | ---: |
| T1 | Control Alignment | Translation/rotation error, Move/Look accuracy | 25% |
| T2 | Visual Quality | LAION aesthetic, MUSIQ, flicker, AMT smoothness, HPSv3 | 25% |
| **T3** | **Input Preservation** | Scene/anchor PSNR, SSIM, LPIPS, DINO and depth AbsRel at return and query; anchor identity | 10% |
| **T4** | **Generated-Content Persistence** | Revisit appearance and depth, reprojected DINO, surface F-score | 10% |
| **T5** | **3D Self-Consistency** | Cross-view depth and DINO consistency, regional scale, Gaussian reconstruction on held-out views | 10% |
| T6 | Temporal Stability | Quality, control and local geometry over 5-second windows | 20% |

Cameras and depth of the generated video are recovered with Depth Anything 3. T3 compares the return and query views with the registered references on input-visible surfaces, and tracks each anchor with SAM 3.1. T4 compares each revisit with the first visit on surfaces seen by both. T5 checks cross-view agreement and renders held-out views from a Gaussian scene built on the generated frames. T6 measures how quality, control and geometry hold up over time, with long videos weighted 70%.

## Dataset

Each trajectory starts at **P0**, passes the query view **Pq**, visits a region outside the input view (**P_first**), explores elsewhere, revisits it (**P_revisit**), and returns to **P0**.

![Trajectory templates](assets/templates.png)

| Source | Type | Short | Long | Reference geometry |
| --- | --- | ---: | ---: | --- |
| ScanNet++ | Real, indoor | 60 | – | Sensor depth + laser-scan mesh |
| SpatialVID | Real | 134 | 74 | Estimated cameras and depth |
| Sekai | Real | 25 | 25 | Estimated cameras and depth |
| MiraData | Real | 21 | 21 | Estimated cameras and depth |
| Self-recorded | Real | 60 | 30 | Estimated cameras and depth |
| Unreal Engine | Simulated | 180 | 90 | Rendered depth, poses, instance IDs |
| **Total** | | **480** | **240** | |

Short cases have 357 frames (22 s) and long cases 961 frames (60 s), at 1280×720 with trajectories sampled at 16 FPS.

## Leaderboard

The latest scores of all evaluated models are on the [project page leaderboard](https://orbia-bench.github.io/#leaderboard).

**Submit your model:** generate videos for all 720 cases and email them to dongyue.lu@u.nus.edu and guianfang@u.nus.edu, with or without your own evaluation results. See the [submission guide](docs/submission.md).

The generated videos of most evaluated models are hosted at [Orbia/Orbia-videos](https://huggingface.co/datasets/Orbia/Orbia-videos). Author-hosted videos and reports are also linked for [WorldCrafter](https://huggingface.co/datasets/Drexubery/WorldCrafter-Fast-Orbia), [Atlas](https://huggingface.co/datasets/mbanani/orbia-submission-atlas), [WorldVerse](https://huggingface.co/datasets/Yuppie1204/WorldVerse-Orbia/tree/main/WorldVerse), and [Canova-Space](https://huggingface.co/datasets/sihchen/canova-orbia).

## Installation

```bash
bash tools/install_evaluation.sh
conda activate orbia-eval
python tools/download_weights.py --workflow evaluation
```

The install script needs Conda, FFmpeg and CUDA 12.8. See [docs/installation.md](docs/installation.md) for details.

## Download the Dataset

```bash
hf download Orbia/Orbia --repo-type dataset --local-dir data/download
python tools/extract_dataset.py --archives data/download --output data/orbia
```


## Run Your Model

Use this section to run your own model on the ORBIA data and produce the videos for [Evaluation](#evaluation).

```bash
pip install -r requirements/models.txt
```

Each case provides an input image, a scene caption and a camera trajectory. `src.models` converts the trajectory into the control your model takes:

- **Camera-conditioned**: camera poses and intrinsics, with helpers for coordinate conventions and resizing. Long trajectories are split into windows automatically.
- **Action-conditioned**: `W A S D` (move) and `I J K L` (look) keys, per generation block or as timed key presses.
- **Image+text-to-video**: a timed motion description appended to the caption, e.g. "move forward for 3 seconds, then turn left by 60 degrees".

Copy a template and fill in your model call:

| Model type | Template | Method to implement |
| --- | --- | --- |
| Camera-conditioned | [examples/camera_model.py](examples/camera_model.py) | `generate_with_poses` |
| Action-conditioned | [examples/action_model.py](examples/action_model.py) | `generate_with_actions` |
| Image+text-to-video | [examples/text_model.py](examples/text_model.py) | `generate_segment` |

Then generate and evaluate:

```bash
python generate.py --model examples.camera_model:MyCameraModel \
  --dataset data/orbia --output videos/my-model
python evaluate.py --videos videos/my-model/videos.jsonl
```

See [docs/models.md](docs/models.md) for details.

## Evaluation

Use this section if you already have generated videos for the ORBIA cases. To generate them with your model first, see [Run Your Model](#run-your-model).

**1. Prepare videos.** Put one video per case in a folder and name it after the case ID. Short cases need 357 frames and long cases 961 frames, where frame *i* follows the *i*-th requested camera pose. We recommend saving at 16 FPS, the timeline of the trajectories; any resolution works.

```text
videos/my-model/
├── case_0001.mp4
├── case_0002.mp4
└── ...
```

**2. Run evaluation.**

```bash
# all tiers
python evaluate.py --videos videos/my-model

# selected tiers, multiple GPUs
python evaluate.py --videos videos/my-model --tiers T3 T4 --devices 0,1,2,3
```

For each video, the evaluator recovers cameras and depth with DA3 (DA3 Streaming for long videos), computes the per-case metrics, and then normalizes and averages them into tier scores. For action-conditioned models add `--control-profile action_only`; for image+text-to-video models add `--group ti2v`.

**3. Read the results.** Scores and ranks are written to `results/scores/scores.csv`, and per-case measurements to `results/<model>/results/<case_id>/report.json`. Rerunning the command resumes unfinished cases. See [docs/v1.1.md](docs/v1.1.md) for what changed in v1.1 and [docs/evaluation.md](docs/evaluation.md) for options and scoring details.

## Data Construction

![Construction pipeline](assets/construction.png)

Each case pairs two registered RGB-D views (input and query) with a synthesized trajectory that passes through both and returns to the start. The pipeline has four steps:

1. **Select reference views.** Read or estimate cameras and depth, then choose input/query pairs whose relative motion fits a trajectory template.
2. **Discover and verify anchors.** Qwen3.5 proposes static, distinctive landmarks; SAM 3.1 segments them in both views; masks are filtered by area and connectivity; tracking checks that both masks show the same object; back-projection with depth finds the anchor surfaces visible in both views.
3. **Synthesize trajectories and revisits.** Fit the template through the two views, check camera clearance against the scene geometry, select revisits to regions outside the input view, and extend the case to one minute with three revisits.
4. **Rank and review.** Rank candidates by image sharpness, anchor quality, trajectory quality and revisit quality, filter scenes with a VLM review, inspect the remaining cases in a browser, and export the accepted ones with a VLM-written scene caption.

The sources differ in how geometry and anchors are obtained:

| Source | Geometry | Anchors |
| --- | --- | --- |
| SpatialVID | Released cameras and depth | Qwen3.5 + SAM 3.1 + tracking |
| Sekai, MiraData | Estimated from the video with DA3 or ViPE | Qwen3.5 + SAM 3.1 + tracking |
| Self-recorded | Estimated from the video with DA3 or ViPE | Chosen during recording, segmented with SAM 3.1 |
| ScanNet++ | Sensor depth and COLMAP cameras | Rendered from the semantic mesh |
| Unreal Engine | Rendered depth and cameras | Selected scene actors, masks from object IDs |

```bash
# real videos
python tools/build_dataset.py --config configs/construction/spatialvid.local.json --stage geometry
# ... candidates, annotate, review, export

# Unreal Engine
python tools/build_ue.py plan --config configs/ue.json
# ... render in Unreal Editor, then extract and convert
```

See [construction/README.md](construction/README.md) and [unreal/README.md](unreal/README.md) for the full steps. Both pipelines output the released dataset format ([docs/data.md](docs/data.md)).

## Repository Structure

```text
orbia/
├── evaluate.py            # evaluate generated videos
├── generate.py            # run a model on ORBIA cases
├── src/
│   ├── metrics/           # T1–T6 metrics and scoring
│   ├── backends/          # DA3, SAM 3.1 and per-GPU evaluation workers
│   ├── models/            # adapters for camera / action / image+text models
│   ├── data/              # dataset loading and packaging
│   ├── construction/      # real-video construction: sources, anchors, revisits, ranking
│   ├── trajectory/        # six trajectory templates and minute-long extensions
│   ├── ue/                # Unreal Engine planning, extraction and export
│   └── utils/             # camera models and geometry
├── examples/              # model adapter templates
├── tools/                 # installation, weights, dataset, construction and submission tools
├── unreal/                # scripts run inside Unreal Editor
├── configs/               # evaluation and construction configs
├── skills/                # agent skills
└── docs/
```

## Agent Skills

The [skills/](skills/) folder has three skills for coding agents such as Claude Code or Codex, covering the common workflows:

| Skill | Use it to |
| --- | --- |
| [orbia-generation](skills/orbia-generation/SKILL.md) | Wrap your model and generate videos for all cases |
| [orbia-evaluation](skills/orbia-evaluation/SKILL.md) | Evaluate videos and read the scores |
| [orbia-submission](skills/orbia-submission/SKILL.md) | Prepare, check and send a leaderboard submission |

For Claude Code, copy them into your project with `mkdir -p .claude/skills && cp -r skills/* .claude/skills/`, then ask e.g. "run my model on ORBIA". Other agents can read the `SKILL.md` files directly.

## Acknowledgements

ORBIA builds on [SpatialVID](https://github.com/NJU-3DV/SpatialVID), [Sekai](https://github.com/Lixsp11/sekai-codebase), [MiraData](https://github.com/mira-space/MiraData), [ScanNet++](https://github.com/scannetpp/scannetpp), [ViPE](https://github.com/nv-tlabs/vipe), [Depth Anything 3](https://github.com/ByteDance-Seed/Depth-Anything-3), [SAM 3](https://github.com/facebookresearch/sam3), [Qwen3.5](https://github.com/QwenLM/Qwen3.5), [DINOv2](https://github.com/facebookresearch/dinov2), [VBench](https://github.com/Vchitect/VBench), [WBench](https://github.com/meituan-longcat/WBench), [AMT](https://github.com/MCG-NKU/AMT), [HPSv3](https://github.com/MizzenAI/HPSv3), [LPIPS](https://github.com/richzhang/PerceptualSimilarity), [gsplat](https://github.com/nerfstudio-project/gsplat) and [Open3D](https://github.com/isl-org/Open3D). We thank the authors for releasing their code and data.

## License

The code is released under [Apache-2.0](LICENSE). The [dataset](https://huggingface.co/datasets/Orbia/Orbia) is released under CC BY-NC-SA 4.0 for non-commercial research; data derived from SpatialVID, Sekai, MiraData and ScanNet++ also keeps the terms of its source. Third-party models follow their own licenses.
