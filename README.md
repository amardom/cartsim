# CARTSIM
A C++/Python project for simulating CAR-T interactions with tumor cells in 3D and running parallel parameter studies.

The synthetic examples below explore CAR-T treatment scenarios motivated by B-cell acute lymphoblastic leukemia (B-ALL), including questions relevant to CD19-directed therapies. B-ALL provides the biological motivation; these examples do not reproduce disease-specific biology or bone marrow architecture. The spatial arrangement is an idealized experimental setup, antigen recognition is simplified, and the model parameters have not been biologically calibrated. Antigens A and B are abstract labels rather than calibrated representations of specific targets.

## Which model leukemic target cells survive broader antigen targeting?

Three matched simulations compare recognition of antigen A, antigen B, and either antigen in a mixed population of model leukemic target cells. The analysis tracks surviving cells that are outside the recognition policy and those that remain recognizable.

![Single- and dual-antigen recognition in a mixed population of model leukemic target cells](docs/media/antigen-coverage.gif)

## Can residual model leukemic target cells regrow as CAR-T effectors are lost?

Compare 200 retained effectors, 200 effectors subject to loss, and 400 retained effectors against 200 initial model leukemic target cells. Surviving model target cells can divide, allowing an initial response to be followed by regrowth. Here, retained means that no effector loss process is applied; effectors can still move away from the target cells in the open domain. The analysis varies effector count and persistence across repeated simulations. The video shows an outcome-selected illustrative replicate from this campaign, not a typical outcome or an estimated relapse probability.

![Initial response and residual leukemic cell regrowth under different effector conditions](docs/media/response-and-regrowth.gif)
