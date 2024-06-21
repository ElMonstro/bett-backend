import os

import boto3


class ParameterStore:
    """A utility class for fetching parameters from AWS Systems Manager Parameter Store
    and setting them as environment variables.
    """

    def __init__(self, **client_kwargs):
        """Initializes the ParameterStore client.

        :param client_kwargs: Keyword arguments to be passed to the boto3 SSM client
        """
        self.client = boto3.client("ssm", **client_kwargs)
        self._path_delimiter = "/"

    @staticmethod
    def update_environment_variables(parameter_dict):
        """Sets parameters as environment variables if they are not already set.

        :param parameter_dict: A dictionary of parameters to set as environment variables
        """
        for k, v in parameter_dict.items():
            os.environ.setdefault(k, v)

    def get_parameters_by_path(self, path):
        """Fetches all parameters under a given path from the SSM Parameter Store.

        :param path: The path under which the parameters are stored
        :return: A dictionary of parameter names and their values
        """
        kwargs = {"Path": path, "Recursive": True, "WithDecryption": True}
        parameters = []
        while True:
            result = self.client.get_parameters_by_path(**kwargs)
            parameters += result.get("Parameters")
            next_token = result.get("NextToken")
            if next_token is None:
                break
            kwargs.update({"NextToken": next_token})

        return {self._extract_key(param): param["Value"] for param in parameters}

    def _extract_key(self, parameter):
        """Extracts the key name from the full path of a parameter.

        :param parameter: The parameter dictionary containing 'Name' and 'Value'
        :return: The extracted key name
        """
        key = parameter["Name"]
        return key.split(self._path_delimiter)[-1]
