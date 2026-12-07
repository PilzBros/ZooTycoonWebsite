# What is missing, and why

This file tells which parts of the Zoo Tycoon website (`microsoft.com/games/zootycoon/`, October 2001 to 2007) this site does not have. `known_missing.txt` lists each missing link that the link check accepts. The block at the end of this file lists each missing address with its reason.

## Downloads on download.microsoft.com

The download pages link to animal packs, scenarios, language files, patches, trial versions and videos on `download.microsoft.com`. That host is not part of this site. We do not keep copies of these files on this site. Each link to a file with a Wayback Machine capture goes to that capture. The raw store keeps a copy of each captured file.

The pages link to 56 files. The Wayback Machine has captures of 49 of them. These 7 files have no capture:

| File | Reason |
| --- | --- |
| `download/1/a/4/1a4f0bbe-…/zooty1_300k.wmv` | The Internet Archive did not capture this address. |
| `download/1/a/4/1a4f0bbe-…/zooty2_300k.wmv` | The Internet Archive did not capture this address. |
| `download/1/a/4/1a4f0bbe-…/zoo_marine_300k.wmv` | The Internet Archive did not capture this address. |
| `download/d/6/3/d63169eb-…/zootycoon_ESTP.zip` | The Internet Archive did not capture this address. The same file name is captured at a different address (`download/b/c/e/bcedaa16-…/zootycoon_ESTP.zip`). |
| `download/zootycoon/zoo1/Patch/10.12/WXP/EN-US/ztpatch.exe` | The Internet Archive has only "not found" captures. The same file is captured without `/zoo1/` in the address. |
| `download/zootycoon/zoo1/Update/11.0/W9X2KMeXP/EN-US/magnet.ztd` | The Internet Archive has only "not found" captures. The same file is captured without `/zoo1/` in the address. |
| `download/zootycoon/zoo1/Update/11.0b/W9X2KMeXP/EN-US/lang009.dll` | The Internet Archive has only "not found" captures. The same file is captured without `/zoo1/` in the address. |

The links to these 7 files do not change. They go to `download.microsoft.com`, which does not have the files now.

## Files from other folders of microsoft.com

The pages also use pictures and scripts from other folders of `microsoft.com`, for example the Microsoft toolbar (`/library/toolbar/`) and the Microsoft Games icons (`/games/home/images/`). The site has the captured copies of these files at their original addresses. The block at the end of this file lists the files that the Internet Archive did not capture.

## Links to other parts of microsoft.com

A link to a page of `microsoft.com` outside the Zoo Tycoon folders goes to its Wayback Machine capture from the time of the page. Examples are the Microsoft home page, the support pages and the shop. The Zoo Tycoon 2 pages (`/games/zootycoon/zoo2/`) are a different site. Their links also go to the Wayback Machine until that site is ready.

## Server programs

The polls and the contest form sent their answers to `/games/home/survey/`. The postcard form sent its data to `send.asp`, and the toolbar search box used `/library/toolbar/3.0/search.aspx`. These were programs on the Microsoft server. A static copy cannot do their work. The forms stay on the pages, but they do not work.

<!-- gaps:start -->
## Addresses that the pages link to, but that we do not have

The `gaps` tool of the kit makes this section from the link check and the capture index. Do not edit this section. To make it again after a build, do this command: `bash kit/wsk.sh gaps zootycoon --write`.

| Reason | Pages | Images | Flash | Other files | Links |
| --- | ---: | ---: | ---: | ---: | ---: |
| The Internet Archive did not capture this address. | 26 | 118 | 3 | 9 | 1409 |
| The Internet Archive has only redirect captures of this address. | 20 | 54 | 0 | 1 | 414 |
| The Internet Archive has only error captures (for example "not found") of this address. | 0 | 125 | 0 | 9 | 16227 |
| The Internet Archive has only redirect captures and error captures of this address. | 3 | 9 | 0 | 4 | 264 |
| The Internet Archive has captures of this address only outside the official dates of the site. | 0 | 10 | 0 | 1 | 79 |
| The capture of the page does not have this anchor. | | | | | 135 |

### The Internet Archive did not capture this address.

- `/games/zootycoon/` (6): `beastinshowrules.asp` (3 links), `hintsandtips_animalcare_meiolania.asp` (4 links), `hintsandtips_free_bench.asp` (4 links), `hintsandtips_free_fence.asp` (4 links), `strategy_design.asp`, `strategy_technical.asp`
- `/games/zootycoon/converterrex/postcard/images/` (1): `shim.gif` (26 links)
- `/games/zootycoon/downloads/` (1): `zoo_tycoon_fsk.zip` (7 links)
- `/games/zootycoon/img/` (31): `hints_free_admission_lg.jpg`, `hints_free_clean_slate_lg.jpg`, `hints_free_first_exhibit_lg.jpg`, `hints_free_game_type_lg.jpg`, `hints_free_maint_lg.jpg`, `hints_free_male_vs_female_lg.jpg`, `hints_free_name_exhibit_lg.jpg`, `hints_free_path_fancy_lg.jpg`, `hints_free_path_lg.jpg`, `hints_free_place_gate_lg.jpg`, `hints_free_place_zookeeper_lg.jpg`, `hints_free_snack_lg.jpg`, `hints_free_staff_info_lg.jpg`, `hints_free_toidy_lg.jpg`, `hints_free_trash_lg.jpg`, `hints_free_undo.jpg` (3 links), `hints_profit_animaltheater.jpg` (5 links), `hints_profit_bulldozer.jpg` (5 links), `hints_profit_carousel.jpg` (5 links), `hints_profit_compost.jpg` (5 links), `hints_profit_elephantride.jpg` (5 links), `hints_profit_giftshop.jpg` (5 links), `hints_profit_giftstand.jpg` (5 links), `hints_profit_restaurant.jpg` (5 links), `scenarios_allosaurus.gif` (3 links), `scenarios_anteater.gif` (5 links), `scenarios_baboon.gif` (5 links), `scenarios_giantpanda.gif` (5 links), `scenarios_okapi.gif` (5 links), `scenarios_whitebengaltiger.gif` (4 links), `sections_survey.gif`
- `/games/zootycoon/img/marinemania_screens/` (3): `marinemania_ss_15.jpg` (3 links), `marinemania_ss_17.jpg` (3 links), `marinemania_ss_18.jpg` (5 links)
- `/games/zootycoon/marinemania/downloads/` (1): `zoo_tycoon_fsk.zip`
- `/games/zootycoon/marinemania/img/` (1): `cg_editorschoice.gif`
- `/games/zootycoon/msn/` (20): `nav.swf`, `screen10.asp`, `screen13.asp`, `screen14.asp`, `screen16.asp`, `screen18.asp`, `screen20.asp`, `screen21.asp`, `screen22.asp`, `screen23.asp`, `screen26.asp`, `screen3.asp`, `screen5.asp`, `waterfall.swf`, `zooty2_110k.wvx`, `zooty2_300k.wvx`, `zooty2_56k.wvx`, `zooty3_110k.wvx`, `zooty3_300k.wvx`, `zooty3_56k.wvx`
- `/games/zootycoon/msn/dinodigs/` (3): `navdino.swf` (2 links), `systemrequirements.asp`, `zookeepers.asp`
- `/games/zootycoon/msn/downloads/` (1): `zoo_tycoon_demo_2001.avi`
- `/games/zootycoon/msn/img/` (8): `bluefang_logo.gif` (3 links), `buy_amazon.jpg`, `buy_bestbuy.jpg`, `dinodigs_r1_c1.jpg` (2 links), `sections_visuals.gif`, `spacer.gif` (15 links), `zebra-anim.gif`, `zt_body__r1_c6.jpg`
- `/games/zootycoon/msn/img/screens/` (18): `screen1.jpg`, `screen11.jpg`, `screen11_th.gif`, `screen14_th.gif`, `screen16_th.gif`, `screen2.jpg`, `screen20_th.gif`, `screen21_th.gif`, `screen22_th.gif`, `screen23_th.gif`, `screen24.jpg`, `screen24_th.gif`, `screen25.jpg`, `screen25_th.gif`, `screen3_th.gif`, `screen5_th.gif`, `screen7.jpg`, `screen7_th.gif`
- `/games/zootycoon/zoo1/img/` (44): `animal_ibex.gif` (3 links), `enviro_kangaroo.jpg` (4 links), `hints_design_grid_1.gif` (4 links), `hints_design_grid_2.gif` (4 links), `hints_free_admission_lg.jpg` (2 links), `hints_free_bench_lg.jpg` (2 links), `hints_free_clean_slate_lg.jpg` (2 links), `hints_free_fence_lg.jpg` (2 links), `hints_free_first_exhibit_lg.jpg`, `hints_free_game_type_lg.jpg` (2 links), `hints_free_maint_lg.jpg` (2 links), `hints_free_male_vs_female_lg.jpg` (2 links), `hints_free_name_exhibit_lg.jpg` (2 links), `hints_free_path_fancy_lg.jpg` (2 links), `hints_free_path_lg.jpg` (2 links), `hints_free_place_female_lion_lg.jpg` (4 links), `hints_free_place_gate_lg.jpg` (2 links), `hints_free_snack_lg.jpg` (2 links), `hints_free_staff_info_lg.jpg` (2 links), `hints_free_toidy_lg.jpg` (2 links), `hints_free_trash_lg.jpg` (2 links), `hints_free_undo.jpg` (5 links), `hints_profit_animaltheater.jpg` (4 links), `hints_profit_aqua.gif` (7 links), `hints_profit_burgerstand.jpg` (4 links), `hints_profit_carousel.jpg` (4 links), `hints_profit_compost.jpg` (4 links), `hints_profit_elephantride.jpg` (4 links), `hints_profit_entrance.jpg` (4 links), `hints_profit_giftshop.jpg` (4 links), `hints_profit_giftstand.jpg` (4 links), `hints_profit_icecream.jpg` (4 links), `hints_profit_pizza.jpg` (4 links), `hints_profit_restaurant.jpg` (4 links), `hints_profit_stegoputt.jpg` (4 links), `scenarios_anteater.gif` (7 links), `scenarios_baboon.gif` (7 links), `scenarios_cats_gate_tool.jpg` (9 links), `scenarios_cats_suitability.jpg` (9 links), `scenarios_cloudleopard.gif` (7 links), `scenarios_giantpanda.gif` (8 links), `scenarios_giraffe.gif` (7 links), `scenarios_paradisescreen1.jpg` (7 links), `scenarios_paradisescreen2.jpg` (7 links)
- `/games/zootycoon/zoo1/img/dino_screens/` (2): `dinodigs_screen_1.jpg` (7 links), `dinodigs_screen_2.jpg` (7 links)
- `/games/zootycoon/zoo1/img/marinemania_screens/` (6): `marinemania_ss_12.jpg` (2 links), `marinemania_ss_15.jpg` (2 links), `marinemania_ss_16.jpg` (2 links), `marinemania_ss_17.jpg` (2 links), `marinemania_ss_7.jpg` (2 links), `marinemania_ss_8.jpg` (2 links)
- `/games/zootycoon/zoo1/img/screens/` (4): `screen12.jpg` (2 links), `screen15.jpg` (2 links), `screen17.jpg` (2 links), `screen6.jpg` (2 links)
- `/library/mnp/2/aspx/` (1): `css.aspx`
- `/library/toolbar/3.0/` (4): `css.aspx` (326 links), `gradient.aspx` (2 links), `index.html` (325 links), `noscript.aspx` (325 links)
- `/mnp_utility.mspx/` (1): `templatecss`

### The Internet Archive has only redirect captures of this address.

- `/games/zootycoon/` (10): `community.asp` (10 links), `faq_general.asp` (4 links), `hintsandtips_animalcare_giantanteater.asp` (5 links), `hintsandtips_animalcare_magnet.asp` (6 links), `hintsandtips_animalcare_olivebaboon.asp` (5 links), `hintsandtips_animalcare_sheep.asp` (5 links), `hintsandtips_animalcare_zebra2.asp` (5 links), `hintsandtips_faq_zootycoon.asp` (8 links), `strategy_money.asp`, `sybex_strategy.asp` (4 links)
- `/games/zootycoon/bis/` (4): `farrah.jpg`, `kubi.jpg`, `next.gif` (10 links), `starlet.jpg`
- `/games/zootycoon/dinodigs/` (2): `endangeredspecies.asp` (2 links), `zoodesign.asp` (5 links)
- `/games/zootycoon/downloads/` (1): `zootycoon_camel.wav` (39 links)
- `/games/zootycoon/img/` (21): `animal_beluga.jpg` (3 links), `animal_chimpanzee.gif` (4 links), `animal_greatwhiteshark.jpg` (6 links), `animal_jellyfish.jpg` (2 links), `animal_narwhal.jpg` (4 links), `animal_orca.jpg` (4 links), `animal_porpoise.jpg` (2 links), `animal_tigershark.jpg` (3 links), `enviro_blackbear.jpg` (7 links), `enviro_calisealion.jpg` (7 links), `hints_beauty_fountain.gif` (4 links), `hints_free_place_female_lion_lg.jpg` (2 links), `hints_kids.gif` (6 links), `hints_profit_burgerstand.jpg` (5 links), `hints_profit_entrance.jpg` (5 links), `hints_profit_icecream.jpg` (5 links), `hints_profit_pizza.jpg` (5 links), `hints_profit_stegoputt.jpg` (5 links), `magnet_box_lg.jpg` (2 links), `scenarios_cats_gate_tool.jpg` (2 links), `scenarios_cats_suitability.jpg` (2 links)
- `/games/zootycoon/img/animal_icons/` (2): `zt_asianblackbear.jpg` (5 links), `zt_magnet.jpg` (5 links)
- `/games/zootycoon/img/screens/` (3): `screen16.jpg` (6 links), `screen19.jpg` (5 links), `screen24.jpg` (5 links)
- `/games/zootycoon/marinemania/` (2): `endangeredspecies.asp`, `sybexstrategy.asp` (6 links)
- `/games/zootycoon/zoo1/` (6): `faq_general.asp` (8 links), `hintsandtips_animalcare_magnet.asp` (6 links), `hintsandtips_animalcare_olivebaboon.asp` (7 links), `hintsandtips_animalcare_zebra2.asp` (5 links), `hintsandtips_faq_zootycoon.asp` (8 links), `sybex_strategy.asp` (8 links)
- `/games/zootycoon/zoo1/img/` (20): `animal_allosaurus.gif` (7 links), `animal_anteater.gif` (5 links), `animal_baboon.gif` (4 links), `animal_chimpanzee.gif` (4 links), `animal_gallimimus.jpg` (4 links), `animal_magnet.jpg` (14 links), `animal_smilodon.jpg` (8 links), `enviro_africanwarthog.jpg` (4 links), `enviro_bighorn.jpg` (4 links), `enviro_blackbear.jpg` (6 links), `enviro_calisealion.jpg` (6 links), `enviro_crocodile.jpg` (3 links), `enviro_emperorpenguin.jpg` (7 links), `enviro_gemsbok.jpg` (7 links), `enviro_graywolf.jpg` (5 links), `enviro_hyena.jpg` (3 links), `enviro_zebra.jpg` (5 links), `hills_valleys.gif` (32 links), `sybex_cover_sm.jpg` (5 links), `zootycoon2_4.jpg` (2 links)
- `/games/zootycoon/zoo1/img/animal_icons/` (1): `zt_asianelephant.jpg` (3 links)
- `/games/zootycoon/zoo1/img/screens/` (1): `screen19.jpg` (2 links)
- `/games/zootycoon/zootycoon2/img/` (2): `zootycoon2_screen_2.jpg`, `zootycoon2_screen_4.jpg`

### The Internet Archive has only error captures (for example "not found") of this address.

- `/games/zootycoon/bis/` (6): `colliet_th.jpg` (13 links), `farrah_th.jpg` (13 links), `hansa_th.jpg` (13 links), `jewel_th.jpg` (13 links), `magnet_th.jpg` (13 links), `tombi_th.jpg` (13 links)
- `/games/zootycoon/dinodigs/downloads/` (1): `zoo_tycoon_fsk.zip`
- `/games/zootycoon/downloads/` (4): `zoo_tycoon_demo_2001.avi` (16 links), `zootycoon_gorilla.wav` (39 links), `zootycoon_hyena.wav` (39 links), `zootycoon_rhino.wav` (39 links)
- `/games/zootycoon/img/` (69): `animal_ankylosaurus.gif` (6 links), `animal_anteater.gif` (5 links), `animal_apatosaurus.gif` (6 links), `animal_baboon.gif` (5 links), `animal_coelophysis.gif` (8 links), `animal_herrerasaurus.jpg` (2 links), `animal_kentrosaurus.gif` (7 links), `animal_lambeosaurus.jpg` (5 links), `animal_plateosaurus.jpg` (8 links), `animal_styracosaurus.gif` (4 links), `animal_velociraptor.gif` (8 links), `animal_woolymammoth.jpg` (7 links), `animal_woolyrhino.jpg` (5 links), `beastinshow_winner_sm.gif` (4 links), `behindthescenes_duncan.gif` (4 links), `blueribbon-vote.gif`, `dd_logo_sm.gif` (2 links), `dinodigs_r3_c1.jpg` (2 links), `enviro_africanbuffalo.jpg` (6 links), `enviro_africanwarthog.jpg` (7 links), `enviro_americanbison.jpg` (8 links), `enviro_crocodile.jpg` (6 links), `enviro_siberiantiger.jpg` (7 links), `hints_combined1.gif` (6 links), `hints_combined2.gif` (6 links), `hints_combined3.gif` (6 links), `hints_combined4.gif` (6 links), `hints_design_fork_1.gif` (5 links), `hints_design_fork_2.gif` (5 links), `hints_design_fork_3.gif` (5 links), `hints_design_leaf_2.gif`, `hints_design_leaf_3.gif`, `hints_free_admission_sm.jpg` (4 links), `hints_free_bench_sm.jpg` (4 links), `hints_free_clean_slate_sm.jpg` (4 links), `hints_free_female.jpg` (4 links), `hints_free_fence_sm.jpg` (4 links), `hints_free_first_exhibit_sm.jpg` (4 links), `hints_free_game_type_sm.jpg` (4 links), `hints_free_maint_sm.jpg` (4 links), `hints_free_male.jpg` (4 links), `hints_free_male_vs_female_sm.jpg` (4 links), `hints_free_name_exhibit_sm.jpg` (4 links), `hints_free_name_lion_sm.jpg` (4 links), `hints_free_path_fancy_sm.jpg` (4 links), `hints_free_path_sm.jpg` (4 links), `hints_free_place_female_lion_sm.jpg` (4 links), `hints_free_place_gate_sm.jpg` (4 links), `hints_free_place_zookeeper_sm.jpg` (4 links), `hints_free_rotate.jpg` (4 links), `hints_free_snack_sm.jpg` (4 links), `hints_free_staff_info_sm.jpg` (4 links), `hints_free_toidy_sm.jpg` (4 links), `hints_free_track.jpg` (4 links), `hints_free_tracked.jpg` (4 links), `hints_free_trash_sm.jpg` (4 links), `hints_mermaid.gif` (5 links), `logo_aias.gif`, `marinemania_icon.gif` (2 links), `marinemania_r1_c1.jpg` (14 links), `marinemania_r2_c1.jpg` (14 links), `marinemania_r2_c3.jpg` (14 links), `marinemania_r5_c1.jpg` (14 links), `marinemania_r6_c1.jpg` (14 links), `nwf_mug.gif` (4 links), `scenarios_trex.gif` (4 links), `sybex_cover_sm.jpg` (7 links), `uzk_button.gif`, `ztn_r1_c1.jpg` (11 links)
- `/games/zootycoon/img/animal_icons/` (38): `dd_ankylosaurus.jpg` (143 links), `dd_iguanodon.jpg` (143 links), `dd_stegosaurus.jpg` (143 links), `dd_tyrannosaurusrex.jpg` (143 links), `dd_velociraptor.jpg` (143 links), `dd_woolymammoth.jpg` (151 links), `dd_woolyrhino.jpg` (143 links), `mm_harborporpoise.jpg` (79 links), `mm_lionsmanejellyfish.jpg` (79 links), `mm_makoshark.jpg` (79 links), `mm_mantaray.jpg` (79 links), `mm_narwhal.jpg` (79 links), `mm_orca.jpg` (79 links), `mm_pacificoctopus.jpg` (79 links), `mm_pacificwalrus.jpg` (79 links), `mm_southernseaotter.jpg` (79 links), `mm_spermwhale.jpg` (79 links), `mm_tigershark.jpg` (79 links), `mm_westindianmanatee.jpg` (79 links), `zt_africanbuffalo.jpg` (481 links), `zt_africanelephant.jpg` (483 links), `zt_africanwarthog.jpg` (950 links), `zt_americanbighornsheep_male.jpg` (1425 links), `zt_americanbison.jpg` (956 links), `zt_asianelephant.jpg` (8 links), `zt_blackleopard.jpg` (475 links), `zt_blackrhino.jpg` (950 links), `zt_buffaloplus.jpg` (475 links), `zt_californiasealion.jpg` (1425 links), `zt_cheetah.jpg` (475 links), `zt_chimpanzee.jpg` (475 links), `zt_cloudedleopard.jpg` (475 links), `zt_dromedarycamel.jpg` (950 links), `zt_elephantplus.jpg` (475 links), `zt_emperorpenguin.jpg` (950 links), `zt_gemsbok.jpg` (475 links), `zt_giraffe.jpg` (475 links), `zt_lowlandgorilla_male.jpg` (950 links)
- `/games/zootycoon/img/dino_screens/` (1): `dinodigs_screen_1_th.jpg` (9 links)
- `/games/zootycoon/img/marinemania_screens/` (5): `marinemania_ss_15_th.jpg` (6 links), `marinemania_ss_16_th.jpg` (6 links), `marinemania_ss_17_th.jpg` (6 links), `marinemania_ss_18_th.jpg` (6 links), `marinemania_ss_9_th.jpg` (6 links)
- `/games/zootycoon/img/screens/` (1): `screen25.jpg` (6 links)
- `/games/zootycoon/zoo1/` (1): `zoo_tycoon_sybex_official_strategy_guide_sample_chapter.pdf` (25 links)
- `/games/zootycoon/zoo1/dinodigs/img/` (1): `spacer.gif` (264 links)
- `/games/zootycoon/zoo1/dinodigs/video/` (3): `zootycoon_dinosaurdigs_60sec_110k.wmv` (5 links), `zootycoon_dinosaurdigs_60sec_300k.wmv` (5 links), `zootycoon_dinosaurdigs_60sec_56k.wmv` (5 links)
- `/games/zootycoon/zootycoon2/img/` (4): `screen1_th.gif` (4 links), `screen2_th.gif` (4 links), `screen3_th.gif` (4 links), `screen4_th.gif` (4 links)

### The Internet Archive has only redirect captures and error captures of this address.

- `/games/zootycoon/downloads/` (4): `zootycoon_baboon.wav` (39 links), `zootycoon_elephant.wav` (39 links), `zootycoon_ibex.wav` (39 links), `zootycoon_tiger.wav` (39 links)
- `/games/zootycoon/img/` (7): `animal_hammerheadshark.jpg` (4 links), `hints_staff_drt.gif` (3 links), `hints_staff_infopanel.gif` (3 links), `hints_staff_maintenance.gif` (3 links), `hints_staff_scientist.gif` (4 links), `hints_staff_tour_guide.gif` (3 links), `sections_behindthescenes.gif` (47 links)
- `/games/zootycoon/zoo1/` (3): `community.asp` (21 links), `hintsandtips_animalcare_giantanteater.asp` (7 links), `hintsandtips_animalcare_sheep.asp` (7 links)
- `/games/zootycoon/zoo1/img/` (1): `animal_woolymammoth.jpg` (5 links)
- `/games/zootycoon/zootycoon2/img/` (1): `zootycoon2_screen_1.jpg`

### The Internet Archive has captures of this address only outside the official dates of the site.

- `/games/zootycoon/` (1): `zoo_marine_300k.asx` (16 links)
- `/games/zootycoon/bis/` (1): `starlet_th.jpg` (13 links)
- `/games/zootycoon/img/` (3): `msnkidslogo.jpg` (7 links), `nwf_logo.gif` (11 links), `surveybutton.gif` (5 links)
- `/games/zootycoon/img/marinemania_screens/` (4): `marinemania_ss_12.jpg` (3 links), `marinemania_ss_14.jpg` (7 links), `marinemania_ss_16.jpg` (4 links), `marinemania_ss_19.jpg` (4 links)
- `/games/zootycoon/zoo1/img/` (1): `octopus_pillar.gif` (8 links)
- `/games/zootycoon/zootycoon2/img/` (1): `zootycoon2_screen_3.jpg`

### The capture of the page does not have this anchor.

- `/games/zootycoon/dinodigs/index.html__sort-category.html#hint`
- `/games/zootycoon/dinodigs/index.html__sort-product-version.html#hint`
- `/games/zootycoon/dinodigs/index.html__sort-title.html#hint`
- `/games/zootycoon/faq_dinodigs.asp#top`
- `/games/zootycoon/hintsandtips_freeform.asp#scene`
- `/games/zootycoon/index.html__sort-category.html#hint`
- `/games/zootycoon/index.html__sort-product-version.html#hint`
- `/games/zootycoon/index.html__sort-title.html#hint`
- `/games/zootycoon/marinemania/index.html__sort-category.html#hint`
- `/games/zootycoon/marinemania/index.html__sort-product-version.html#hint`
- `/games/zootycoon/marinemania/index.html__sort-title.html#hint`
- `/games/zootycoon/zoo1/dinodigs/index.html__sort-category.html#hint`
- `/games/zootycoon/zoo1/dinodigs/index.html__sort-product-version.html#hint`
- `/games/zootycoon/zoo1/dinodigs/index.html__sort-title.html#hint`
- `/games/zootycoon/zoo1/faq_dinodigs.asp#top`
- `/games/zootycoon/zoo1/hintsandtips_freeform.asp#scene`
- `/games/zootycoon/zoo1/index.html__sort-category.html#hint`
- `/games/zootycoon/zoo1/index.html__sort-product-version.html#hint`
- `/games/zootycoon/zoo1/index.html__sort-title.html#hint`
- `/games/zootycoon/zoo1/marinemania/index.html__sort-category.html#hint`
- `/games/zootycoon/zoo1/marinemania/index.html__sort-product-version.html#hint`
- `/games/zootycoon/zoo1/marinemania/index.html__sort-title.html#hint`
- `/history/games-zootycoon-faq_dinodigs_asp/20030617151449.html#top`
- `/history/games-zootycoon-faq_dinodigs_asp/20030801083739.html#top`
- `/history/games-zootycoon-faq_dinodigs_asp/20031210090947.html#top`
- `/history/games-zootycoon-hintsandtips_freeform_asp/20030625184321.html#scene`
- `/history/games-zootycoon-hintsandtips_freeform_asp/20030803150435.html#scene`
- `/history/games-zootycoon-hintsandtips_freeform_asp/20031004111211.html#scene`
- `/history/games-zootycoon-zoo1-faq_dinodigs_asp/20040715164434.html#top`
- `/history/games-zootycoon-zoo1-faq_dinodigs_asp/20040923181954.html#top`
- `/history/games-zootycoon-zoo1-faq_dinodigs_asp/20041212212220.html#top`
- `/history/games-zootycoon-zoo1-faq_dinodigs_asp/20050206091129.html#top`
- `/history/games-zootycoon-zoo1-faq_dinodigs_asp/20050323131952.html#top`
- `/history/games-zootycoon-zoo1-faq_dinodigs_asp/20050723074418.html#top`
- `/history/games-zootycoon-zoo1-faq_dinodigs_asp/20051104025019.html#top`
- `/history/games-zootycoon-zoo1-hintsandtips_freeform_asp/20040710071834.html#scene`
- `/history/games-zootycoon-zoo1-hintsandtips_freeform_asp/20040921032551.html#scene`
- `/history/games-zootycoon-zoo1-hintsandtips_freeform_asp/20041012175933.html#scene`
- `/history/games-zootycoon-zoo1-hintsandtips_freeform_asp/20050116091941.html#scene`
- `/history/games-zootycoon-zoo1-hintsandtips_freeform_asp/20050306100138.html#scene`
- `/history/games-zootycoon-zoo1-hintsandtips_freeform_asp/20051026031823.html#scene`
- `/history/games-zootycoon-zoo1-hintsandtips_freeform_asp/20051217053527.html#scene`

<!-- gaps:end -->
