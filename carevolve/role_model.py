"""The role model's public interface, used by notebooks 07 and 08 and the tests."""
from carevolve.data.role_data import load_role_data
from carevolve.domain.roles import (
    MODELS,
    SPEC_TYPES,
    SPLITS,
    apply_temperature,
    assign_specialisation,
    class_weights,
    fit_temperature,
    make_model,
    scores,
    shap_values,
    spec_columns,
    spec_similarity,
    split_index,
    suggest,
    top_k_accuracy,
)

__all__ = ['SPLITS', 'split_index', 'top_k_accuracy', 'scores', 'class_weights', 'MODELS', 'make_model', 'apply_temperature', 'fit_temperature', 'shap_values', 'suggest', 'SPEC_TYPES', 'spec_columns', 'spec_similarity', 'assign_specialisation', 'load_role_data']
