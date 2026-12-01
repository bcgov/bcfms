from django.db import migrations
from arches.app.models import models

update_notes = "224 - Made study_area and project_name exportable"
graph_slug = "project_sandbox"


def make_nodes_exportable(apps, schema_editor):
    source_graph = models.Graph.objects.get(
        slug=graph_slug, source_identifier__isnull=True
    )
    draft_graph = source_graph.draft.first()
    if not draft_graph:
        draft_graph = source_graph.create_draft_graph()

    study_area = models.Node.objects.get(
        graph=draft_graph,
        alias="study_area",
        is_immutable=False,
    )
    study_area.exportable = True
    study_area.fieldname = "STUDYAREA"
    study_area.save()

    project_name = models.Node.objects.get(
        graph=draft_graph,
        alias="project_name",
        is_immutable=False,
    )
    project_name.exportable = True
    project_name.fieldname = "PROJ_NAME"
    project_name.save()

    source_graph.promote_draft_graph_to_active_graph()
    source_graph.publish(notes=update_notes)

    target_graph = models.Graph.objects.get(
        slug=graph_slug, source_identifier__isnull=True
    )
    instances = models.ResourceInstance.objects.filter(graph=target_graph).exclude(
        graph_publication_id=target_graph.publication_id
    )
    print(f"Updating {instances.count()} instances")
    models.ResourceInstance.objects.filter(graph=target_graph).exclude(
        graph_publication_id=target_graph.publication_id
    ).update(graph_publication_id=target_graph.publication_id)
    print("Instances updated.")


def revert_exportable_nodes(apps, schema_editor):
    current_graph = models.Graph.objects.get(
        slug=graph_slug, source_identifier__isnull=True
    )
    if current_graph.publication.notes == update_notes:
        print(f"Setting {current_graph} to be the latest version")
        published_graphs = models.GraphXPublishedGraph.objects.filter(
            graph=current_graph
        ).order_by("-published_time")
        print(f"Found {published_graphs.count()} published graphs")
        if published_graphs[0].notes == update_notes:
            print(f"Generated graph is the latest version")
            print(f"{published_graphs[1].graph.is_active}")
            print(f"{published_graphs[1].notes}")
            published = models.PublishedGraph.objects.get(
                publication_id=published_graphs[1].publicationid
            )
            serialized_graph = published.serialized_graph
            graph = models.Graph.objects.get(graphid=published_graphs[1].graph.graphid)
            graph.restore_state_from_serialized_graph(serialized_graph=serialized_graph)

            target_graph = models.Graph.objects.get(
                slug=graph_slug, source_identifier__isnull=True
            )
            instances = models.ResourceInstance.objects.filter(
                graph=target_graph
            ).exclude(graph_publication_id=target_graph.publication_id)
            print(f"Updating {instances.count()} instances")
            models.ResourceInstance.objects.filter(graph=target_graph).exclude(
                graph_publication_id=target_graph.publication_id
            ).update(graph_publication_id=target_graph.publication_id)
            print("Instances updated.")
            published_graph = models.GraphXPublishedGraph.objects.get(
                notes=update_notes
            )
            if published_graph:
                print(f"Deleting {published_graph}")
                published_graph.delete()


class Migration(migrations.Migration):
    dependencies = [
        ("bcfms", "0154_fix_remainder_checkbox_boolean_tile_data"),
    ]

    operations = [
        migrations.RunPython(make_nodes_exportable, revert_exportable_nodes),
    ]
